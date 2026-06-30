"""
Business Impact Attribution — connects findings to estimated business exposure.

Today: rule-based heuristic (reachable critical = High exposure estimate).
Gen6: ML model trained on fleet outcomes.

IMPORTANT: exposure_level is never a dollar amount — the uncertainty is too
high and dollar estimates create false precision and liability. Use
relative scores and qualitative labels only.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Literal


class ExposureLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class BusinessImpact:
    finding_id: str
    exposure_level: ExposureLevel
    blast_radius_context: str
    fix_roi_estimate: float
    confidence: Literal["high", "medium", "low"]
    methodology: str


_SEVERITY_EXPOSURE: dict[str, ExposureLevel] = {
    "critical": ExposureLevel.HIGH,
    "high": ExposureLevel.HIGH,
    "medium": ExposureLevel.MEDIUM,
    "low": ExposureLevel.LOW,
    "info": ExposureLevel.LOW,
}


def estimate_business_impact(
    finding_id: str,
    *,
    severity: str,
    is_reachable: bool = False,
    module_context: str = "unknown module",
    fix_effort_hours: float = 4.0,
) -> BusinessImpact:
    """
    Heuristic rule-based impact estimation.

    Gen6 upgrade path: replace with ML model trained on fleet resolution outcomes.
    Model inputs: severity, reachability, module criticality, CVSS, CWE category,
    historical fix velocity for similar findings in this codebase.
    """
    base_exposure = _SEVERITY_EXPOSURE.get(severity.lower(), ExposureLevel.MEDIUM)
    if is_reachable and base_exposure == ExposureLevel.MEDIUM:
        base_exposure = ExposureLevel.HIGH

    blast_radius = f"{module_context}"
    if is_reachable:
        blast_radius += " — reachable from public entry point"

    fix_roi = max(0.1, 10.0 / max(fix_effort_hours, 0.1)) if base_exposure == ExposureLevel.HIGH else 1.0

    return BusinessImpact(
        finding_id=finding_id,
        exposure_level=base_exposure,
        blast_radius_context=blast_radius,
        fix_roi_estimate=round(fix_roi, 3),
        confidence="medium",
        methodology="heuristic-v1",
    )
