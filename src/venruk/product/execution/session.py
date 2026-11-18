"""Engineering Session lifecycle + JSONL SessionStore (E1).

Sessions never mutate the workspace (§17); every state change appends a
trace event and is persisted to ``.venruk/store/execution_sessions.jsonl``
(additive store — no data migration, §24).

Execution events (§14) are appended to
``.venruk/store/execution_events.jsonl`` and mirrored onto the Gen3 outcome
event bus (ENG-0006 spine) so Program 14 can subscribe to
``execution.outcome.recorded`` without new infrastructure.
"""
from __future__ import annotations

import json
import threading
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.product.execution.models import (
    EngineeringSession,
    is_valid_session_transition,
)

SESSIONS_FILENAME = "execution_sessions.jsonl"
EVENTS_FILENAME = "execution_events.jsonl"


class SessionTransitionError(ValueError):
    """Raised on an invalid session state transition (§16)."""


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class SessionStore:
    """Append-friendly JSONL store; latest record per session_id wins."""

    def __init__(self, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()
        self._store_dir = self._root / ".venruk" / "store"
        self._sessions_path = self._store_dir / SESSIONS_FILENAME
        self._events_path = self._store_dir / EVENTS_FILENAME
        self._lock = threading.Lock()

    @property
    def sessions_path(self) -> Path:
        return self._sessions_path

    @property
    def events_path(self) -> Path:
        return self._events_path

    def save(self, session: EngineeringSession) -> None:
        with self._lock:
            self._store_dir.mkdir(parents=True, exist_ok=True)
            with self._sessions_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(session.to_dict(), default=str) + "\n")

    def get(self, session_id: str) -> EngineeringSession | None:
        latest: dict[str, Any] | None = None
        if not self._sessions_path.exists():
            return None
        with self._sessions_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("session_id") == session_id:
                    latest = record
        return EngineeringSession.from_dict(latest) if latest else None

    def list_ids(self) -> list[str]:
        ids: list[str] = []
        seen: set[str] = set()
        if not self._sessions_path.exists():
            return ids
        with self._sessions_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    sid = json.loads(line).get("session_id", "")
                except json.JSONDecodeError:
                    continue
                if sid and sid not in seen:
                    seen.add(sid)
                    ids.append(sid)
        return ids

    def append_event(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        attribution: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Persist an execution event (§14) and mirror it on the event bus."""
        from venruk.platform.intel_b2 import attach_attribution

        event_payload = dict(payload)
        if attribution is not None:
            event_payload = attach_attribution(event_payload, attribution)
        record = {
            "event_type": event_type,
            "payload": event_payload,
            "produced_at": _now_iso(),
        }
        with self._lock:
            self._store_dir.mkdir(parents=True, exist_ok=True)
            with self._events_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")
        self._publish(event_type, event_payload)
        return record

    @staticmethod
    def _publish(event_type: str, payload: dict[str, Any]) -> None:
        """Best-effort mirror onto the Gen3 outcome event bus (ENG-0006)."""
        try:
            from venruk.platform.event_bus import get_outcome_event_bus
            from venruk.platform.outcome_contracts import OutcomeEvent

            get_outcome_event_bus().publish(
                OutcomeEvent(
                    organization_id=str(payload.get("organization", "default")),
                    recommendation_id=str(
                        payload.get("session_id", "") or payload.get("patch_id", "")
                    ),
                    recommendation_title=event_type,
                    outcome_type=event_type,
                    source="product.execution",
                    metadata=payload,
                )
            )
        except Exception:
            pass


class SessionRuntime:
    """Engineering Session lifecycle owner (open → … → closed, §16)."""

    def __init__(self, store: SessionStore) -> None:
        self._store = store

    def open(
        self,
        *,
        repository: str,
        commit_sha: str = "",
        branch: str = "",
        organization: str = "default",
        user: str = "anonymous",
        trigger: str = "cli",
        workspace_snapshot_id: str = "",
        feature_flags: tuple[str, ...] = (),
    ) -> EngineeringSession:
        session = EngineeringSession.open(
            repository=repository,
            commit_sha=commit_sha,
            branch=branch,
            organization=organization,
            user=user,
            trigger=trigger,
            workspace_snapshot_id=workspace_snapshot_id,
            feature_flags=feature_flags,
        )
        session = self._traced(session, "session.opened", {"trigger": trigger})
        self._store.save(session)
        from venruk.platform.intel_b2 import TriggerType, build_attribution_envelope

        _valid_triggers: set[str] = {
            "manual",
            "auto_apply",
            "pr_webhook",
            "ci_gate",
            "copilot",
        }
        attribution_trigger: TriggerType = (
            trigger if trigger in _valid_triggers else "manual"  # type: ignore[assignment]
        )
        attribution = build_attribution_envelope(
            actor_type="human" if user not in ("system", "anonymous") else "system",
            actor_id=f"user:{user}" if user not in ("system", "anonymous") else "system:venruk",
            task_ref=session.session_id,
            trigger=attribution_trigger,
            tenant_id=organization,
            repo_id=repository,
        )
        self._store.append_event(
            "execution.session.opened",
            {
                "session_id": session.session_id,
                "repo": repository,
                "sha": commit_sha,
                "trigger": trigger,
                "organization": organization,
            },
            attribution=attribution,
        )
        return session

    def transition(
        self,
        session: EngineeringSession,
        target: str,
        *,
        detail: dict[str, Any] | None = None,
    ) -> EngineeringSession:
        if not is_valid_session_transition(session.status, target):
            raise SessionTransitionError(
                f"Invalid session transition {session.status!r} → {target!r} "
                f"(session {session.session_id})"
            )
        updated = self._traced(
            replace(session, status=target),
            f"session.{target}",
            detail or {},
        )
        if target in ("closed", "failed"):
            updated = replace(updated, closed_at=_now_iso())
        self._store.save(updated)
        return updated

    def bind_snapshot(
        self, session: EngineeringSession, snapshot_id: str
    ) -> EngineeringSession:
        """Pin workspace snapshot for immutability guarantee (ENG-0005)."""
        updated = self._traced(
            replace(session, workspace_snapshot_id=snapshot_id),
            "session.snapshot_bound",
            {"snapshot_id": snapshot_id},
        )
        self._store.save(updated)
        return updated

    def close(
        self,
        session: EngineeringSession,
        *,
        outcome_id: str = "",
        failed: bool = False,
    ) -> EngineeringSession:
        target = "failed" if failed else "closed"
        if session.status in ("closed", "failed"):
            return session
        updated = self._traced(
            replace(session, status=target, outcome_id=outcome_id, closed_at=_now_iso()),
            f"session.{target}",
            {"outcome_id": outcome_id},
        )
        self._store.save(updated)
        return updated

    @staticmethod
    def _traced(
        session: EngineeringSession, event: str, detail: dict[str, Any]
    ) -> EngineeringSession:
        entry = {"event": event, "at": _now_iso(), **detail}
        return replace(session, trace=(*session.trace, entry))
