"""ENG-0308 — Workspace session memory continuity (Sprint 4)."""
from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass
class WorkspaceSession:
    session_id: str
    workspace_id: str
    actor_hash: str
    tenant_id: str
    last_mode: str
    last_intent: str
    last_query: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "workspace_id": self.workspace_id,
            "actor_hash": self.actor_hash,
            "tenant_id": self.tenant_id,
            "last_mode": self.last_mode,
            "last_intent": self.last_intent,
            "last_query": self.last_query,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkspaceSession:
        return cls(
            session_id=str(data.get("session_id", "")),
            workspace_id=str(data.get("workspace_id", "")),
            actor_hash=str(data.get("actor_hash", "")),
            tenant_id=str(data.get("tenant_id", "default")),
            last_mode=str(data.get("last_mode", "engineering")),
            last_intent=str(data.get("last_intent", "review")),
            last_query=str(data.get("last_query", "")),
            updated_at=str(data.get("updated_at", "")),
        )


class WorkspaceSessionMemory:
    """Persists last mode/intent per workspace across reloads (filesystem JSONL)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "store" / "workspace_sessions.jsonl"
        self._lock = threading.Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def _hash_actor(self, actor: str) -> str:
        import hashlib

        return hashlib.sha256(actor.encode("utf-8")).hexdigest()[:16]

    def save(
        self,
        *,
        workspace_id: str,
        actor: str,
        tenant_id: str = "default",
        mode: str = "engineering",
        intent_kind: str = "review",
        query: str = "",
        session_id: str | None = None,
    ) -> WorkspaceSession:
        actor_hash = self._hash_actor(actor)
        existing = self.load(workspace_id=workspace_id, actor=actor)
        session = WorkspaceSession(
            session_id=session_id or (existing.session_id if existing else f"wsess-{uuid.uuid4().hex[:12]}"),
            workspace_id=workspace_id,
            actor_hash=actor_hash,
            tenant_id=tenant_id,
            last_mode=mode,
            last_intent=intent_kind,
            last_query=query,
            updated_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            records: list[dict[str, Any]] = []
            if self._path.exists():
                for line in self._path.read_text().splitlines():
                    if line.strip():
                        records.append(json.loads(line))
            records = [
                r for r in records
                if not (r.get("workspace_id") == workspace_id and r.get("actor_hash") == actor_hash)
            ]
            records.append(session.to_dict())
            self._path.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        return session

    def load(self, *, workspace_id: str, actor: str) -> WorkspaceSession | None:
        actor_hash = self._hash_actor(actor)
        if not self._path.exists():
            return None
        match: WorkspaceSession | None = None
        for line in self._path.read_text().splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            if data.get("workspace_id") == workspace_id and data.get("actor_hash") == actor_hash:
                match = WorkspaceSession.from_dict(data)
        return match
