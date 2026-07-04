"""ENG-0107 — Business Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.business_impact import portfolio_exposure
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class BusinessIntelligenceView:
    business_impact: dict[str, Any]
    executive_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "business_impact": self.business_impact,
            "executive_summary": self.executive_summary,
        }


def derive_business_intelligence(workspace: EngineeringWorkspace, **_: Any) -> BusinessIntelligenceView:
    repo = workspace.repository_summary
    exposure = portfolio_exposure([], tenant_id=workspace.repo_id)
    impact = exposure.to_dict() if hasattr(exposure, "to_dict") else {"level": str(exposure)}
    return BusinessIntelligenceView(
        business_impact=impact,
        executive_summary={
            "health_status": workspace.health.status,
            "risk_classification": workspace.health.risk_classification,
            "finding_count": repo.finding_count,
        },
    )
