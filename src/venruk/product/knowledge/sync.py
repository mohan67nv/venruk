"""Living Documentation Sync (K6) — stale detection + selective refresh.

Subscribes to ``scan.completed``, ``execution.outcome.recorded``, and
``learning.lesson.recorded`` (program §14). Scheduling follows the
``brief_scheduler`` stub pattern (ENG-0703) — no duplicate scheduler.

Feature flag: ``product.knowledge.sync`` (default OFF, §22).
"""
from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from venruk.product.feature_flags import is_product_enabled

if TYPE_CHECKING:
    from venruk.product.knowledge.knowledge_objects import KnowledgeObjectGenerator
    from venruk.product.knowledge.store import KnowledgeRepository
    from venruk.workspace.models import EngineeringWorkspace

SYNC_JOBS_FILENAME = "sync_jobs.jsonl"
DEFAULT_SYNC_SCHEDULE = "0 6 * * *"
DEFAULT_STALE_THRESHOLD_DAYS = 7

_sync_registered: set[str] = set()
_sync_lock = threading.Lock()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class SyncResult:
    """Outcome of a documentation sync run (§14 knowledge.sync.completed)."""

    job_id: str
    status: str  # scheduled | running | completed | partial | skipped
    refreshed_n: int
    stale_remaining: int
    snapshot_id: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "refreshed_n": self.refreshed_n,
            "stale_remaining": self.stale_remaining,
            "snapshot_id": self.snapshot_id,
            "message": self.message,
        }


class DocumentationSync:
    """Event-driven + scheduled living documentation refresh."""

    def __init__(
        self,
        store: KnowledgeRepository,
        generator: KnowledgeObjectGenerator,
        *,
        project_root: Path | str = ".",
        derive_intelligence: Callable[..., Any] | None = None,
    ) -> None:
        self._store = store
        self._generator = generator
        self._root = Path(project_root).resolve()
        self._jobs_path = self._root / ".venruk" / "knowledge" / SYNC_JOBS_FILENAME
        self._derive = derive_intelligence
        self._lock = threading.Lock()

    def sync(
        self,
        workspace: EngineeringWorkspace,
        *,
        force: bool = False,
    ) -> SyncResult:
        """Refresh **only stale** knowledge objects (K6 acceptance)."""
        job_id = f"sync.{uuid.uuid4().hex[:12]}"
        if not force and not is_product_enabled("product.knowledge.sync"):
            result = SyncResult(
                job_id=job_id,
                status="skipped",
                refreshed_n=0,
                stale_remaining=len(self._store.stale_objects()),
                message="product.knowledge.sync is disabled",
            )
            self._save_job(result)
            return result

        self._store.mark_stale_for_snapshot_drift(workspace.snapshot_id)
        stale_ids = {o.object_id for o in self._store.stale_objects()}
        if not stale_ids:
            result = SyncResult(
                job_id=job_id,
                status="completed",
                refreshed_n=0,
                stale_remaining=0,
                snapshot_id=workspace.snapshot_id,
                message="nothing stale",
            )
            self._save_job(result)
            self._emit_completed(result)
            return result

        intelligence = self._derive_intelligence(workspace)
        candidates = self._generator.generate(workspace, intelligence)
        refreshed = 0
        for obj in candidates:
            if obj.object_id not in stale_ids:
                continue
            _, event = self._store.upsert_fresh(obj)
            if event in ("knowledge.object.created", "knowledge.object.refreshed"):
                refreshed += 1

        stale_remaining = len(self._store.stale_objects())
        status = "completed" if stale_remaining == 0 else "partial"
        result = SyncResult(
            job_id=job_id,
            status=status,
            refreshed_n=refreshed,
            stale_remaining=stale_remaining,
            snapshot_id=workspace.snapshot_id,
        )
        self._save_job(result)
        self._emit_completed(result)
        return result

    def on_scan_completed(self, snapshot_id: str) -> int:
        """Mark objects stale when scan snapshot drifts."""
        return self._store.mark_stale_for_snapshot_drift(snapshot_id)

    def on_execution_outcome(self, *, repository: str, session_id: str) -> int:
        """Mark timeline + risk objects stale after execution outcomes."""
        _ = repository
        marked = 0
        for obj in self._store.list_all():
            if obj.stale:
                continue
            if obj.type in ("timeline_entry", "risk", "metric"):
                self._store.mark_object_stale(obj.object_id, reason="execution_outcome")
                marked += 1
        if marked == 0 and session_id:
            self._store.emit_event(
                "knowledge.sync.triggered",
                {"reason": "execution.outcome.recorded", "session_id": session_id},
            )
        return marked

    def on_learning_lesson(self, *, lesson_id: str, topic: str = "") -> int:
        """Mark capability/evidence objects stale when lessons are recorded."""
        _ = lesson_id, topic
        marked = 0
        for obj in self._store.list_all():
            if obj.stale:
                continue
            if obj.type in ("capability", "evidence", "decision"):
                self._store.mark_object_stale(obj.object_id, reason="learning_lesson")
                marked += 1
        return marked

    def schedule_sync(
        self,
        workspace: EngineeringWorkspace,
        *,
        cron_expr: str = DEFAULT_SYNC_SCHEDULE,
    ) -> SyncResult:
        """Enqueue sync job (brief_scheduler pattern — background thread)."""
        job_id = f"sync.{uuid.uuid4().hex[:12]}"
        pending = SyncResult(
            job_id=job_id,
            status="scheduled",
            refreshed_n=0,
            stale_remaining=len(self._store.stale_objects()),
            snapshot_id=workspace.snapshot_id,
            message=f"cron={cron_expr}",
        )
        self._save_job(pending)
        thread = threading.Thread(
            target=self._run_scheduled,
            args=(workspace, job_id),
            daemon=True,
        )
        thread.start()
        return pending

    def register_subscribers(self) -> None:
        """Wire outcome bus handlers once per project root."""
        key = str(self._root)
        with _sync_lock:
            if key in _sync_registered:
                return
            from venruk.platform.event_bus import get_outcome_event_bus

            sync = self

            def _outcome_handler(event: Any) -> None:
                if getattr(event, "outcome_type", "") != "execution.outcome.recorded":
                    return
                meta = getattr(event, "metadata", {}) or {}
                sync.on_execution_outcome(
                    repository=str(meta.get("repository", "")),
                    session_id=str(meta.get("session_id", "")),
                )

            get_outcome_event_bus().subscribe("execution.outcome.recorded", _outcome_handler)

            def _lesson_handler(event: Any) -> None:
                if getattr(event, "outcome_type", "") != "learning.lesson.recorded":
                    return
                meta = dict(getattr(event, "metadata", {}) or {})
                sync.on_learning_lesson(
                    lesson_id=str(meta.get("lesson_id", "")),
                    topic=str(meta.get("category", "")),
                )

            get_outcome_event_bus().subscribe("learning.lesson.recorded", _lesson_handler)
            _sync_registered.add(key)

    def mark_aged_stale(self, *, threshold_days: int = DEFAULT_STALE_THRESHOLD_DAYS) -> int:
        """Age-based staleness for scheduled sweeps."""
        cutoff = datetime.now(UTC) - timedelta(days=threshold_days)
        marked = 0
        for obj in self._store.list_all():
            if obj.stale:
                continue
            try:
                created = datetime.fromisoformat(obj.created_at)
            except ValueError:
                continue
            if created < cutoff:
                self._store.mark_object_stale(obj.object_id, reason="age_threshold")
                marked += 1
        return marked

    def _run_scheduled(self, workspace: EngineeringWorkspace, job_id: str) -> None:
        try:
            self.mark_aged_stale()
            self.sync(workspace, force=True)
        except Exception as exc:
            failed = SyncResult(
                job_id=job_id,
                status="partial",
                refreshed_n=0,
                stale_remaining=len(self._store.stale_objects()),
                message=str(exc)[:500],
            )
            self._save_job(failed)

    def _derive_intelligence(self, workspace: EngineeringWorkspace) -> Any:
        if self._derive is not None:
            return self._derive(workspace, project_root=self._root)
        from venruk.app.core_coordinator import get_platform_core_coordinator

        return get_platform_core_coordinator().derive_intelligence(
            workspace, project_root=self._root
        )

    def _emit_completed(self, result: SyncResult) -> None:
        self._store.emit_event(
            "knowledge.sync.completed",
            {
                "job_id": result.job_id,
                "refreshed_n": result.refreshed_n,
                "stale_remaining": result.stale_remaining,
                "status": result.status,
            },
        )

    def _save_job(self, result: SyncResult) -> None:
        record = {**result.to_dict(), "timestamp": _now_iso()}
        with self._lock:
            self._jobs_path.parent.mkdir(parents=True, exist_ok=True)
            with self._jobs_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")


def reset_sync_subscriber_registry() -> None:
    """Test helper — clear sync subscriber registration cache."""
    with _sync_lock:
        _sync_registered.clear()
