"""Risk Intelligence service."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.services._helpers import reachable_finding_count
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class RiskIntelligence:
    risk_delta: dict[str, Any]
    risk_trends: dict[str, Any]
    top_risks: dict[str, Any]
    reachability_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "risk_delta": self.risk_delta,
            "risk_trends": self.risk_trends,
            "top_risks": self.top_risks,
            "reachability_summary": self.reachability_summary,
        }


def derive_risk_intelligence(
    workspace: EngineeringWorkspace,
    *,
    trend_series: dict[str, list[dict[str, Any]]] | None = None,
) -> RiskIntelligence:
    repo = workspace.repository_summary
    reachable = reachable_finding_count(workspace)
    risk_score = repo.critical_count * 10 + repo.high_count * 5
    return RiskIntelligence(
        risk_delta={
            "classification": workspace.health.risk_classification,
            "risk_score": risk_score,
            "introduced": max(0, repo.finding_count - repo.critical_count),
            "fixed": 0,
            "regressed": repo.critical_count,
            "since": "last scan",
        },
        risk_trends={"series": (trend_series or {}).get("risk_score", []), "source": "trend_store"},
        top_risks={
            "critical": repo.critical_count,
            "high": repo.high_count,
            "items": [
                {"severity": "critical", "count": repo.critical_count},
                {"severity": "high", "count": repo.high_count},
            ],
        },
        reachability_summary={
            "reachable_findings": reachable,
            "total_findings": len(workspace.findings),
            "coverage_pct": round((reachable / len(workspace.findings) * 100), 1) if workspace.findings else 0.0,
        },
    )
