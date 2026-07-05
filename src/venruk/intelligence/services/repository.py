"""Repository Intelligence service."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class RepositoryIntelligence:
    repository_summary: dict[str, Any]
    repository_metadata: dict[str, Any]
    repository_memory: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository_summary": self.repository_summary,
            "repository_metadata": self.repository_metadata,
            "repository_memory": self.repository_memory,
        }


def derive_repository_intelligence(
    workspace: EngineeringWorkspace,
    **_: Any,
) -> RepositoryIntelligence:
    repo = workspace.repository_summary
    return RepositoryIntelligence(
        repository_summary=repo.to_dict(),
        repository_metadata={
            "repo_id": workspace.repo_id,
            "scan_id": workspace.scan_id,
            "snapshot_id": workspace.snapshot_id,
            "scope": workspace.scope.value if hasattr(workspace.scope, "value") else str(workspace.scope),
        },
        repository_memory={"reserved": "gen5", "hook": "repository_intelligence"},
    )
