"""ENG-0104 — Architecture Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.dna_topology import derive_topology_view
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class ArchitectureIntelligence:
    architecture_health: dict[str, Any]
    topology: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "architecture_health": self.architecture_health,
            "topology": self.topology,
        }


def derive_architecture_intelligence(workspace: EngineeringWorkspace, **_: Any) -> ArchitectureIntelligence:
    repo = workspace.repository_summary
    return ArchitectureIntelligence(
        architecture_health={
            "grade": repo.grade,
            "score": repo.overall_score,
            "review_status": workspace.review.status.value if workspace.review else "none",
        },
        topology=derive_topology_view(workspace),
    )
