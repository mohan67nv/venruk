"""ENG-0004 — Engineering Memory continuity service."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.contracts.workspace_memory import WorkspaceMemorySession
from venruk.platform.engineering_memory_bridge import record_workspace_session
from venruk.workspace.models import EngineeringWorkspace


class EngineeringMemoryService:
    """Session continuity over workspace memory JSONL store."""

    ENG_ID = "ENG-0004"

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._sessions_path = self._root / ".venruk" / "store" / "workspace_sessions.jsonl"

    def record(self, workspace: EngineeringWorkspace, *, tenant_id: str = "default") -> WorkspaceMemorySession:
        return record_workspace_session(workspace, self._root, tenant_id=tenant_id)

    def list_sessions(self, *, tenant_id: str | None = None, limit: int = 50) -> list[WorkspaceMemorySession]:
        if not self._sessions_path.exists():
            return []
        sessions: list[WorkspaceMemorySession] = []
        for line in self._sessions_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                session = WorkspaceMemorySession.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                continue
            if tenant_id is None or session.tenant_id == tenant_id:
                sessions.append(session)
        return sessions[-limit:]

    def latest_for_repo(self, repo_id: str) -> WorkspaceMemorySession | None:
        matches = [s for s in self.list_sessions(limit=500) if s.repo_id == repo_id]
        return matches[-1] if matches else None
