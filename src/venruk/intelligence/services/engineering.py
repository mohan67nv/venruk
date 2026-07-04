"""Engineering Intelligence service."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.intelligence.dna_topology import derive_engineering_dna, derive_topology_view
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class EngineeringIntelligence:
    engineering_brief: dict[str, Any]
    engineering_momentum: dict[str, Any]
    architecture_summary: dict[str, Any]
    technical_debt_summary: dict[str, Any]
    engineering_dna: dict[str, Any]
    engineering_topology: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "engineering_brief": self.engineering_brief,
            "engineering_momentum": self.engineering_momentum,
            "architecture_summary": self.architecture_summary,
            "technical_debt_summary": self.technical_debt_summary,
            "engineering_dna": self.engineering_dna,
            "engineering_topology": self.engineering_topology,
        }


def _debt_by_severity(workspace: EngineeringWorkspace) -> dict[str, int]:
    repo = workspace.repository_summary
    medium = low = 0
    for finding in workspace.findings:
        raw = getattr(getattr(finding, "severity", None), "value", finding.severity)
        sev = str(raw).lower()
        if sev == "medium":
            medium += 1
        elif sev == "low":
            low += 1
    remainder = max(0, repo.finding_count - repo.critical_count - repo.high_count - medium - low)
    if remainder and medium == 0 and low == 0:
        medium = remainder
    elif remainder:
        medium += remainder
    counts = {
        "critical": repo.critical_count,
        "high": repo.high_count,
        "medium": medium,
        "low": low,
    }
    return {key: value for key, value in counts.items() if value > 0}


def derive_engineering_intelligence(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    **_: Any,
) -> EngineeringIntelligence:
    repo = workspace.repository_summary
    debt_by_severity = _debt_by_severity(workspace)
    _ = project_root
    return EngineeringIntelligence(
        engineering_brief={
            "finding_count": repo.finding_count,
            "health_status": workspace.health.status,
            "source": "deterministic-v1",
        },
        engineering_momentum={
            "trend": "stable",
            "score": repo.overall_score,
            "reserved": "gen3",
        },
        architecture_summary={
            "grade": repo.grade,
            "score": repo.overall_score,
            "review_status": workspace.review.status.value if workspace.review else "none",
        },
        technical_debt_summary={
            "finding_count": repo.finding_count,
            "by_severity": debt_by_severity,
        },
        engineering_dna=derive_engineering_dna(workspace),
        engineering_topology=derive_topology_view(workspace),
    )
