"""ENG-0004 — workspace continuity hook for Engineering Memory."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from venruk.contracts.workspace_memory import WorkspaceMemorySession
from venruk.workspace.models import EngineeringWorkspace


def record_workspace_session(
    workspace: EngineeringWorkspace,
    project_root: Path | str,
    *,
    tenant_id: str = "default",
) -> WorkspaceMemorySession:
    """
    Persist workspace session continuity for Engineering Memory (ENG-0004).

    Writes to ``.venruk/store/workspace_sessions.jsonl`` — consumed by memory
    intelligence and decision queue enrichment.
    """
    root = Path(project_root).resolve()
    session = WorkspaceMemorySession(
        snapshot_id=workspace.snapshot_id,
        repo_id=workspace.repo_id,
        tenant_id=tenant_id,
        recorded_at=datetime.now(UTC).isoformat(),
    )
    path = root / ".venruk" / "store" / "workspace_sessions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(session.to_dict()) + "\n")
    return session
