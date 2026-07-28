"""ENG-0105 — Quality Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class QualityIntelligence:
    quality_score: dict[str, Any]
    maintainability: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "quality_score": self.quality_score,
            "maintainability": self.maintainability,
        }


def derive_quality_intelligence(workspace: EngineeringWorkspace, **_: Any) -> QualityIntelligence:
    repo = workspace.repository_summary
    medium = low = 0
    for finding in workspace.findings:
        raw = getattr(getattr(finding, "severity", None), "value", finding.severity)
        sev = str(raw).lower()
        if sev == "medium":
            medium += 1
        elif sev == "low":
            low += 1
    return QualityIntelligence(
        quality_score={"overall": repo.overall_score, "grade": repo.grade},
        maintainability={
            "finding_count": repo.finding_count,
            "medium": medium,
            "low": low,
        },
    )
