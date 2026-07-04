"""ENG-0108 — Organization Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class OrganizationIntelligenceView:
    organization_context: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"organization_context": self.organization_context}


def derive_organization_intelligence(workspace: EngineeringWorkspace, **_: Any) -> OrganizationIntelligenceView:
    fleet = workspace.subdocuments.fleet
    return OrganizationIntelligenceView(
        organization_context={
            "repo_id": workspace.repo_id,
            "scope": workspace.scope.value if hasattr(workspace.scope, "value") else str(workspace.scope),
            "fleet_hook": fleet.to_dict() if fleet else None,
            "reserved": "gen7",
        },
    )
