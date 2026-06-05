"""FND4 — scan job registry and async trigger."""
from __future__ import annotations

import base64
import json
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from venruk.contracts.scan_lifecycle import ScanJobStatus, ScanLifecycleEvent
from venruk.core.models import ScanMode
from venruk.platform.sse import get_scan_event_broadcaster


@dataclass
class ScanJob:
    scan_id: str
    repo_id: str
    tenant_id: str
    status: ScanJobStatus
    created_at: str
    updated_at: str
    project_root: str
    scan_mode: str = "quick"
    error_message: str | None = None
    snapshot_id: str | None = None
    cancel_requested: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "tenant_id": self.tenant_id,
            "status": self.status.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "project_root": self.project_root,
            "scan_mode": self.scan_mode,
            "error_message": self.error_message,
            "snapshot_id": self.snapshot_id,
            "cancel_requested": self.cancel_requested,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScanJob:
        return cls(
            scan_id=str(data["scan_id"]),
            repo_id=str(data.get("repo_id", "")),
            tenant_id=str(data.get("tenant_id", "default")),
            status=ScanJobStatus(str(data.get("status", ScanJobStatus.PENDING.value))),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
            project_root=str(data.get("project_root", ".")),
            scan_mode=str(data.get("scan_mode", "quick")),
            error_message=data.get("error_message"),
            snapshot_id=data.get("snapshot_id"),
            cancel_requested=bool(data.get("cancel_requested", False)),
        )


def encode_cursor(scan_id: str) -> str:
    return base64.urlsafe_b64encode(scan_id.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> str:
    pad = "=" * (-len(cursor) % 4)
    return base64.urlsafe_b64decode(cursor + pad).decode()


class ScanManager:
    """Filesystem-backed scan job registry with background execution."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "store" / "scan_jobs.json"
        self._lock = threading.Lock()
        self._running: dict[str, threading.Thread] = {}

    def _load(self) -> dict[str, ScanJob]:
        if not self._path.exists():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        jobs = raw.get("jobs", {})
        return {sid: ScanJob.from_dict(payload) for sid, payload in jobs.items()}

    def _save(self, jobs: dict[str, ScanJob]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": "scan_jobs.v1", "jobs": {sid: job.to_dict() for sid, job in jobs.items()}}
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _upsert(self, job: ScanJob) -> ScanJob:
        with self._lock:
            jobs = self._load()
            jobs[job.scan_id] = job
            self._save(jobs)
        return job

    def get(self, scan_id: str) -> ScanJob | None:
        return self._load().get(scan_id)

    def list_scans(
        self,
        *,
        limit: int = 20,
        cursor: str | None = None,
    ) -> tuple[list[ScanJob], str | None]:
        jobs = sorted(self._load().values(), key=lambda j: j.created_at, reverse=True)
        if cursor:
            try:
                after_id = decode_cursor(cursor)
                ids = [j.scan_id for j in jobs]
                if after_id in ids:
                    idx = ids.index(after_id)
                    jobs = jobs[idx + 1 :]
            except (ValueError, UnicodeDecodeError):
                pass
        page = jobs[:limit]
        next_cursor = encode_cursor(page[-1].scan_id) if len(jobs) > limit and page else None
        return page, next_cursor

    def trigger_scan(
        self,
        *,
        tenant_id: str,
        repo_id: str,
        scan_mode: ScanMode = ScanMode.QUICK,
        on_complete: Callable[[ScanLifecycleEvent], None] | None = None,
    ) -> ScanJob:
        now = datetime.now(UTC).isoformat()
        scan_id = f"scan-{uuid.uuid4().hex[:12]}"
        job = ScanJob(
            scan_id=scan_id,
            repo_id=repo_id,
            tenant_id=tenant_id,
            status=ScanJobStatus.PENDING,
            created_at=now,
            updated_at=now,
            project_root=str(self._root),
            scan_mode=scan_mode.value,
        )
        self._upsert(job)
        broadcaster = get_scan_event_broadcaster()
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.started",
                scan_id=scan_id,
                repo_id=repo_id,
                tenant_id=tenant_id,
                stage="queued",
                progress_pct=0.0,
            )
        )

        def _run() -> None:
            self._execute(job, on_complete=on_complete)

        thread = threading.Thread(target=_run, name=f"venruk-scan-{scan_id}", daemon=True)
        self._running[scan_id] = thread
        thread.start()
        return job

    def cancel_scan(self, scan_id: str) -> bool:
        job = self.get(scan_id)
        if job is None:
            return False
        if job.status in {ScanJobStatus.COMPLETED, ScanJobStatus.FAILED, ScanJobStatus.CANCELLED}:
            return False
        job.cancel_requested = True
        job.status = ScanJobStatus.CANCELLED
        job.updated_at = datetime.now(UTC).isoformat()
        self._upsert(job)
        return True

    def _execute(
        self,
        job: ScanJob,
        *,
        on_complete: Callable[[ScanLifecycleEvent], None] | None,
    ) -> None:
        broadcaster = get_scan_event_broadcaster()
        job.status = ScanJobStatus.RUNNING
        job.updated_at = datetime.now(UTC).isoformat()
        self._upsert(job)
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.stage.completed",
                scan_id=job.scan_id,
                repo_id=job.repo_id,
                tenant_id=job.tenant_id,
                stage="pipeline",
                progress_pct=25.0,
            )
        )
        if job.cancel_requested:
            return
        try:
            from venruk.app.face_service import FaceService

            mode = ScanMode(job.scan_mode)
            bundle = FaceService().build(self._root, persist=True, scan_mode=mode)
            if job.cancel_requested:
                job.status = ScanJobStatus.CANCELLED
                self._upsert(job)
                return
            job.status = ScanJobStatus.COMPLETED
            job.snapshot_id = bundle.snapshot.snapshot_id
            job.updated_at = datetime.now(UTC).isoformat()
            self._upsert(job)
            completed = ScanLifecycleEvent.now(
                "scan.completed",
                scan_id=job.scan_id,
                repo_id=job.repo_id,
                tenant_id=job.tenant_id,
                stage="done",
                progress_pct=100.0,
                metadata={"snapshot_id": bundle.snapshot.snapshot_id},
            )
            broadcaster.publish(completed)
            broadcaster.publish(
                ScanLifecycleEvent.now(
                    "workspace.invalidated",
                    scan_id=job.scan_id,
                    repo_id=job.repo_id,
                    tenant_id=job.tenant_id,
                    metadata={"snapshot_id": bundle.snapshot.snapshot_id},
                )
            )
            if on_complete is not None:
                on_complete(completed)
        except Exception as exc:
            job.status = ScanJobStatus.FAILED
            job.error_message = str(exc)
            job.updated_at = datetime.now(UTC).isoformat()
            self._upsert(job)
            failed = ScanLifecycleEvent.now(
                "scan.failed",
                scan_id=job.scan_id,
                repo_id=job.repo_id,
                tenant_id=job.tenant_id,
                metadata={"error": str(exc)[:500]},
            )
            broadcaster.publish(failed)
            if on_complete is not None:
                on_complete(failed)
