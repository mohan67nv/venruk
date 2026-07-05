"""Security core widget builders from projection."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace


def _reachability_grade(reach: dict[str, Any]) -> str:
    coverage = float(reach.get("coverage_pct", 0.0) or 0.0)
    reachable = int(reach.get("reachable_findings", 0) or 0)
    if reachable > 0 and coverage >= 50:
        return "high"
    if reachable > 0:
        return "medium"
    return "low"


def build_security_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    ctx = projection.workspace
    reach = projection.intelligence.risk.get("reachability_summary", {})
    high_critical = ctx.critical_count + ctx.high_count
    total_findings = ctx.finding_count

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "security-brief",
            {
                "dto_type": "SecurityBriefDTO",
                "headline": f"Security posture — {ctx.critical_count} critical · {ctx.high_count} high",
                "body": [
                    f"{total_findings} total findings · {reach.get('reachable_findings', 0)} reachable.",
                    f"Risk classification: {ctx.risk_classification}.",
                ],
            },
        ),
        WidgetDTO(
            WidgetType.SUMMARY,
            "security-reachability",
            {
                "dto_type": "ReachabilityDTO",
                "grade": _reachability_grade(reach),
                **reach,
            },
        ),
        WidgetDTO(
            WidgetType.CHART,
            "risk-distribution",
            {
                "dto_type": "RiskDistributionDTO",
                "critical": ctx.critical_count,
                "high": ctx.high_count,
                "medium": max(0, ctx.finding_count - high_critical),
                "total": total_findings,
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "dependency-risk",
            {
                "dto_type": "DependencyRiskDTO",
                "count": ctx.dependency_finding_count,
                "severity": "critical" if ctx.dependency_finding_count and ctx.critical_count else "warn",
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "secret-detection",
            {
                "dto_type": "SecretDetectionDTO",
                "count": ctx.secret_finding_count,
                "blocked": ctx.blocked_recommendations,
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "exploitability",
            {
                "dto_type": "ExploitabilityDTO",
                "high_risk_count": high_critical,
                "coverage_pct": reach.get("coverage_pct", 0.0),
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "attack-surface",
            {
                "dto_type": "AttackSurfaceDTO",
                "security_findings": ctx.security_finding_count,
                "total_findings": total_findings,
                "risk_classification": ctx.risk_classification,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "compliance",
            {
                "dto_type": "ComplianceDTO",
                "policy_results": ctx.policy_results_count,
                "blocked_policies": ctx.blocked_policies,
                "approval_required": ctx.approval_required,
            },
        ),
    )


def build_security_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_security_widgets_from_projection(build_engineering_projection(ws, intel))
