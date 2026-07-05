"""ENG-0111 — AI Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class AIIntelligenceView:
    ai_risk_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"ai_risk_summary": self.ai_risk_summary}


def derive_ai_intelligence(workspace: EngineeringWorkspace, **_: Any) -> AIIntelligenceView:
    ai_findings = sum(
        1 for f in workspace.findings if "ai" in str(getattr(f, "rule_id", "")).lower()
    )
    return AIIntelligenceView(
        ai_risk_summary={
            "ai_related_findings": ai_findings,
            "policy_results": len(workspace.policy_results),
            "module": "venruk.ai",
        },
    )
