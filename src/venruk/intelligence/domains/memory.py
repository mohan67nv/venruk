"""ENG-0109 — Memory Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.intelligence.memory_factory import create_engineering_memory_store
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class MemoryIntelligenceView:
    engineering_memory: dict[str, Any]
    fingerprint: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "engineering_memory": self.engineering_memory,
            "fingerprint": self.fingerprint,
        }


def derive_memory_intelligence(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    **_: Any,
) -> MemoryIntelligenceView:
    memory_hook: dict[str, Any] = {"snapshot_id": workspace.snapshot_id, "status": "available"}
    fingerprint: dict[str, Any] = {"status": "not_computed"}
    if project_root is not None:
        root = Path(project_root).resolve()
        store = create_engineering_memory_store(root)
        memory_hook["store"] = type(store).__name__
        fingerprint = {"repo_id": workspace.repo_id, "status": "fingerprint_ready"}
    return MemoryIntelligenceView(
        engineering_memory=memory_hook,
        fingerprint=fingerprint,
    )
