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
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class BusinessImpact:
    finding_id: str
    exploit_probability: float
    blast_radius_multiplier: float
    exposure_level: ExposureLevel
    fix_roi_score: float
    context: str
    methodology: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "exploit_probability": self.exploit_probability,
            "blast_radius_multiplier": self.blast_radius_multiplier,
            "exposure_level": self.exposure_level.value,
            "fix_roi_score": self.fix_roi_score,
            "context": self.context,
            "methodology": self.methodology,
        }


@dataclass(frozen=True)
class PortfolioExposure:
    """
    Aggregate business exposure for a tenant's entire portfolio.

    Executive Mode hero: "Total 30-day exposure: High (auth + payment modules)"
    replaces "12 critical findings." Board Export generates PDF in business language.
    """
    tenant_id: str
    overall_exposure: ExposureLevel
    high_exposure_modules: list[str]
    top_findings_by_roi: list[str]       # finding_ids ordered by fix_roi_score desc
    summary: str                          # plain-language, no CVE jargon
    methodology: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "overall_exposure": self.overall_exposure.value,
            "high_exposure_modules": self.high_exposure_modules,
            "top_findings_by_roi": self.top_findings_by_roi,
            "summary": self.summary,
            "methodology": self.methodology,
        }


# ── Blast radius multipliers (spec §5.5) ─────────────────────────────────────
_BLAST_RADIUS: dict[str, float] = {
    "auth": 3.0, "payment": 3.0, "session": 3.0,
    "api": 1.5, "public": 1.5,
    "internal": 0.3, "test": 0.1, "unknown": 1.0,
}

# ── Exploit probability by severity × reachability ───────────────────────────
_EXPLOIT_PROB: dict[tuple[str, bool], float] = {
    ("critical", True):  0.35,
    ("high",     True):  0.20,
    ("medium",   True):  0.08,
    ("low",      True):  0.02,
    ("critical", False): 0.05,
    ("high",     False): 0.03,
    ("medium",   False): 0.01,
    ("low",      False): 0.005,
}

_SEVERITY_EXPOSURE: dict[str, ExposureLevel] = {
    "critical": ExposureLevel.CRITICAL,
    "high":     ExposureLevel.HIGH,
    "medium":   ExposureLevel.MEDIUM,
    "low":      ExposureLevel.LOW,
    "info":     ExposureLevel.LOW,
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

    Model: exposure = exploit_probability × blast_radius_multiplier × base_exposure_estimate
    Gen6 upgrade: ML model trained on fleet resolution outcomes.
    """
    sev = severity.lower()
    exploit_prob = _EXPLOIT_PROB.get((sev, is_reachable), 0.01)

    # Determine blast radius from module context keyword
    module_key = next(
        (k for k in _BLAST_RADIUS if k in module_context.lower()),
        "unknown",
    )
    blast = _BLAST_RADIUS[module_key]

    # Exposure level: upgrade if reachable + medium
    base_exposure = _SEVERITY_EXPOSURE.get(sev, ExposureLevel.MEDIUM)
    if is_reachable and base_exposure == ExposureLevel.MEDIUM:
        base_exposure = ExposureLevel.HIGH

    context = module_context
    if is_reachable:
        context += " — reachable from public entry point"

    # ROI score: higher = fix this first
    fix_roi = round((exploit_prob * blast * 10.0) / max(fix_effort_hours, 0.5), 3)

    return BusinessImpact(
        finding_id=finding_id,
        exploit_probability=round(exploit_prob, 4),
        blast_radius_multiplier=blast,
        exposure_level=base_exposure,
        fix_roi_score=fix_roi,
        context=context,
        methodology="heuristic-v1",
    )


def portfolio_exposure(
    impacts: list[BusinessImpact],
    *,
    tenant_id: str = "default",
) -> PortfolioExposure:
    """Aggregate per-finding impacts into a portfolio-level exposure summary."""
    if not impacts:
        return PortfolioExposure(
            tenant_id=tenant_id,
            overall_exposure=ExposureLevel.LOW,
            high_exposure_modules=[],
            top_findings_by_roi=[],
            summary="No findings recorded.",
            methodology="heuristic-v1",
        )

    by_roi = sorted(impacts, key=lambda i: i.fix_roi_score, reverse=True)
    levels = [i.exposure_level for i in impacts]
    if ExposureLevel.CRITICAL in levels:
        overall = ExposureLevel.CRITICAL
    elif ExposureLevel.HIGH in levels:
        overall = ExposureLevel.HIGH
    elif ExposureLevel.MEDIUM in levels:
        overall = ExposureLevel.MEDIUM
    else:
        overall = ExposureLevel.LOW

    high_modules = list(dict.fromkeys(
        i.context.split(" —")[0]
        for i in impacts
        if i.exposure_level in {ExposureLevel.CRITICAL, ExposureLevel.HIGH}
    ))

    return PortfolioExposure(
        tenant_id=tenant_id,
        overall_exposure=overall,
        high_exposure_modules=high_modules[:5],
        top_findings_by_roi=[i.finding_id for i in by_roi[:10]],
        summary=f"Total exposure: {overall.value} ({', '.join(high_modules[:2]) or 'no high-risk modules'})",
        methodology="heuristic-v1",
    )
