"""ENG-0113 — Policy Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class PolicyIntelligenceView:
    policy_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"policy_summary": self.policy_summary}


def derive_policy_intelligence(workspace: EngineeringWorkspace, **_: Any) -> PolicyIntelligenceView:
    blocked = workspace.health.blocked_recommendations
    return PolicyIntelligenceView(
        policy_summary={
            "policy_result_count": len(workspace.policy_results),
            "blocked_recommendations": blocked,
            "approval_required": workspace.health.approval_required,
            "module": "venruk.governance",
        },
    )
