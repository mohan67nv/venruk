"""ENG-0103 — Security Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class SecurityIntelligence:
    vulnerability_summary: dict[str, Any]
    secret_summary: dict[str, Any]
    supply_chain_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "vulnerability_summary": self.vulnerability_summary,
            "secret_summary": self.secret_summary,
            "supply_chain_summary": self.supply_chain_summary,
        }


def derive_security_intelligence(workspace: EngineeringWorkspace, **_: Any) -> SecurityIntelligence:
    repo = workspace.repository_summary
    secret_count = sum(
        1 for f in workspace.findings if "secret" in str(getattr(f, "rule_id", "")).lower()
    )
    dep_count = sum(
        1 for f in workspace.findings if "dep" in str(getattr(f, "rule_id", "")).lower()
    )
    return SecurityIntelligence(
        vulnerability_summary={
            "critical": repo.critical_count,
            "high": repo.high_count,
            "finding_count": repo.finding_count,
        },
        secret_summary={"count": secret_count},
        supply_chain_summary={"dependency_findings": dep_count},
    )
