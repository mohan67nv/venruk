"""Face S5 Batch A — catalog widget DTO builders (Engineering hero + Security core)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace

# Catalog widget class name → stable slug (matches frontend registry).
CATALOG_WIDGET_SLUGS: dict[str, str] = {
    "EngineeringBriefWidget": "engineering-brief",
    "DecisionQueueWidget": "decision-queue",
    "RiskDeltaWidget": "risk-delta",
    "IndicatorStripWidget": "indicator-strip",
    "RecommendationListWidget": "recommendation-list",
    "TrendChartWidget": "trend-chart",
    "TechnicalDebtWidget": "technical-debt",
    "ArchitectureHealthWidget": "architecture-health",
    "BenchmarkWidget": "benchmark",
    "HotspotWidget": "hotspot",
    "SecurityBriefWidget": "security-brief",
    "SecurityReachabilityWidget": "security-reachability",
    "RiskDistributionWidget": "risk-distribution",
    "DependencyRiskWidget": "dependency-risk",
    "SecretDetectionWidget": "secret-detection",
    "ExploitabilityWidget": "exploitability",
    "AttackSurfaceWidget": "attack-surface",
    "ComplianceWidget": "compliance",
}

BATCH_A_ENGINEERING_ORDER: tuple[str, ...] = (
    "EngineeringBriefWidget",
    "DecisionQueueWidget",
    "RiskDeltaWidget",
    "IndicatorStripWidget",
    "RecommendationListWidget",
    "TrendChartWidget",
    "TechnicalDebtWidget",
    "ArchitectureHealthWidget",
    "BenchmarkWidget",
    "HotspotWidget",
)

BATCH_A_SECURITY_ORDER: tuple[str, ...] = (
    "SecurityBriefWidget",
    "SecurityReachabilityWidget",
    "RiskDistributionWidget",
    "DependencyRiskWidget",
    "SecretDetectionWidget",
    "ExploitabilityWidget",
    "AttackSurfaceWidget",
    "ComplianceWidget",
)


def catalog_slug(catalog_name: str) -> str:
    return CATALOG_WIDGET_SLUGS.get(catalog_name, catalog_name)


def _indicator_strip(projection: EngineeringProjection) -> list[dict[str, Any]]:
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    momentum = eng.get("engineering_momentum", {})
    trend = momentum.get("trend", "stable")
    trend_arrow = "►" if trend == "stable" else ("▲" if trend == "up" else "▼")
    return [
        {
            "name": "Open findings",
            "value": str(ctx.finding_count),
            "trend": trend_arrow,
            "severity": "critical" if ctx.critical_count else ("warn" if ctx.high_count else "good"),
            "explanation": f"{ctx.critical_count} critical and {ctx.high_count} high severity findings.",
        },
        {
            "name": "Critical exposure",
            "value": str(ctx.critical_count),
            "trend": "►",
            "severity": "critical" if ctx.critical_count else "good",
            "explanation": "Count of critical-severity findings requiring immediate attention.",
        },
        {
            "name": "Repository health",
            "value": f"{ctx.grade} ({ctx.overall_score:.1f})",
            "trend": trend_arrow,
            "severity": "good" if ctx.overall_score >= 75 else "warn",
            "explanation": "Composite score — one named indicator, not the page hero.",
        },
        {
            "name": "Release readiness",
            "value": ctx.health_status,
            "trend": "►",
            "severity": "critical" if ctx.blocked_recommendations else "warn",
            "explanation": (
                f"{ctx.blocked_recommendations} blocked · "
                f"{ctx.approval_required} awaiting approval."
            ),
        },
    ]


def build_engineering_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    risk = projection.intelligence.risk
    decisions = list(ctx.decision_items[:5])
    all_recommendations = list(ctx.decision_items)
    debt = eng.get("technical_debt_summary", {})
    momentum = eng.get("engineering_momentum", {})
    brief = eng.get("engineering_brief", {})
    series = risk.get("risk_trends", {}).get("series") or [
        {"at": projection.produced_at or "now", "value": ctx.overall_score}
    ]

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "engineering-brief",
            {
                "dto_type": "EngineeringBriefDTO",
                "headline": brief.get("headline", f"Repository {projection.repo_id}"),
                "body": [
                    f"{ctx.finding_count} open findings across the repository.",
                    f"Health status: {ctx.health_status} · risk {ctx.risk_classification}.",
                ],
                "repo_id": projection.repo_id,
                "finding_count": ctx.finding_count,
                "health_status": ctx.health_status,
            },
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "decision-queue",
            {
                "dto_type": "DecisionQueueDTO",
                "items": decisions,
                "count": len(decisions),
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "risk-delta",
            {
                "dto_type": "RiskDeltaDTO",
                "classification": risk.get("risk_delta", {}).get("classification", ctx.risk_classification),
                "risk_score": risk.get("risk_delta", {}).get("risk_score", 0),
                "introduced": risk.get("risk_delta", {}).get("introduced", 0),
                "fixed": risk.get("risk_delta", {}).get("fixed", 0),
                "regressed": risk.get("risk_delta", {}).get("regressed", 0),
                "since": risk.get("risk_delta", {}).get("since", "last scan"),
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "indicator-strip",
            {
                "dto_type": "IndicatorStripDTO",
                "indicators": _indicator_strip(projection),
            },
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "recommendation-list",
            {
                "dto_type": "RecommendationListDTO",
                "items": all_recommendations,
                "count": len(all_recommendations),
            },
        ),
        WidgetDTO(
            WidgetType.TREND,
            "trend-chart",
            {
                "dto_type": "TrendSeriesDTO",
                "label": "Engineering momentum",
                "points": series,
                "trend": momentum.get("trend", "stable"),
                "score": momentum.get("score", ctx.overall_score),
            },
        ),
        WidgetDTO(
            WidgetType.CHART,
            "technical-debt",
            {
                "dto_type": "TechnicalDebtDTO",
                "finding_count": debt.get("finding_count", ctx.finding_count),
                "by_severity": debt.get("by_severity", {}),
            },
        ),
        WidgetDTO(
            WidgetType.SUMMARY,
            "architecture-health",
            {
                "dto_type": "ArchitectureHealthDTO",
                **eng.get("architecture_summary", {}),
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "benchmark",
            {
                "dto_type": "BenchmarkDTO",
                "score": ctx.overall_score,
                "grade": ctx.grade,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "hotspot",
            {
                "dto_type": "HotspotDTO",
                "items": list(ctx.hotspot_files),
                "finding_count": ctx.finding_count,
            },
        ),
    )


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


def build_engineering_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_engineering_widgets_from_projection(build_engineering_projection(ws, intel))


def build_security_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_security_widgets_from_projection(build_engineering_projection(ws, intel))
