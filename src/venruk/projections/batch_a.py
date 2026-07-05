"""Face S5 Batch A — catalog widget DTO builders (Engineering hero + Security core)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from venruk.projections.models import WidgetDTO
from venruk.projections.widgets.batch_a.engineering import (
    build_engineering_widgets,
    build_engineering_widgets_from_projection,
)
from venruk.projections.widgets.batch_a.security import (
    _reachability_grade,
    build_security_widgets,
    build_security_widgets_from_projection,
)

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
    "EngineeringTimelineWidget": "engineering-timeline",
    "SecurityBriefWidget": "security-brief",
    "SecurityReachabilityWidget": "security-reachability",
    "RiskDistributionWidget": "risk-distribution",
    "DependencyRiskWidget": "dependency-risk",
    "SecretDetectionWidget": "secret-detection",
    "ExploitabilityWidget": "exploitability",
    "AttackSurfaceWidget": "attack-surface",
    "ComplianceWidget": "compliance",
    "ExecutiveSummaryWidget": "executive-summary",
    "ExecutiveKPIStripWidget": "executive-kpi-strip",
    "ExecutiveRiskPostureWidget": "executive-risk-posture",
    "ExecutiveDecisionsWidget": "executive-decisions",
    "FleetHealthWidget": "fleet-health",
    "PipelineHealthWidget": "pipeline-health",
    "DeploymentHealthWidget": "deployment-health",
    "RepositoryRankingWidget": "repository-ranking",
    "PortfolioTrendWidget": "portfolio-trend",
    "BenchmarkAgainstFleetWidget": "benchmark-against-fleet",
    "LanguageDistributionWidget": "language-distribution",
    "DependencyGraphWidget": "dependency-graph",
    "OwnershipWidget": "ownership",
    "StatusWidget": "status-gate",
    "MilestoneProgressWidget": "milestone-progress",
    "RecommendationCardWidget": "recommendation-card",
    "TrendSparklineWidget": "trend-sparkline",
    "PolicyViolationWidget": "policy-violation",
    "LicenseComplianceWidget": "license-compliance",
    "AuditTrailWidget": "audit-trail",
    "EvidenceTrailWidget": "evidence-trail",
    "VulnerabilityTrendWidget": "vulnerability-trend",
    "ConfidenceWidget": "confidence",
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
    "EngineeringTimelineWidget",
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

BATCH_A_EXECUTIVE_ORDER: tuple[str, ...] = (
    "ExecutiveSummaryWidget",
    "ExecutiveKPIStripWidget",
    "ExecutiveRiskPostureWidget",
    "ExecutiveDecisionsWidget",
)


def catalog_slug(catalog_name: str) -> str:
    from venruk.projections.widget_catalog import catalog_slug_for

    return catalog_slug_for(catalog_name)


def _executive_headline(projection: EngineeringProjection) -> str:
    ctx = projection.workspace
    exec_sum = projection.intelligence.recommendations.get("executive_summary", {})
    grade = ctx.grade
    blocked = ctx.blocked_recommendations
    if blocked:
        return f"Release posture requires attention — {blocked} blocked item(s)"
    return exec_sum.get("headline") or f"Engineering health grade {grade} — overall score {ctx.overall_score:.0f}"


def build_executive_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    """Executive mode — business language, no CVE jargon (Face S6)."""
    from venruk.projections.models import WidgetType

    ctx = projection.workspace
    risk = projection.intelligence.risk
    reach = risk.get("reachability_summary", {})
    decisions = list(ctx.decision_items[:3])
    momentum = projection.intelligence.engineering.get("engineering_momentum", {})

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "executive-summary",
            {
                "dto_type": "ExecutiveSummaryDTO",
                "headline": _executive_headline(projection),
                "body": [
                    f"{ctx.finding_count} open issues across the repository.",
                    f"Health: {ctx.health_status.replace('_', ' ')} · readiness {ctx.risk_classification}.",
                ],
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "executive-kpi-strip",
            {
                "dto_type": "ExecutiveKPIStripDTO",
                "grade": ctx.grade,
                "score": ctx.overall_score,
                "health_status": ctx.health_status,
                "blocked_items": ctx.blocked_recommendations,
                "approval_required": ctx.approval_required,
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "executive-risk-posture",
            {
                "dto_type": "ExecutiveRiskPostureDTO",
                "classification": ctx.risk_classification,
                "reachable_issues": reach.get("reachable_findings", 0),
                "total_issues": ctx.finding_count,
                "trend": momentum.get("trend", "stable"),
            },
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "executive-decisions",
            {
                "dto_type": "ExecutiveDecisionsDTO",
                "items": decisions,
                "count": len(decisions),
            },
        ),
    )


def build_executive_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_executive_widgets_from_projection(build_engineering_projection(ws, intel))


__all__ = [
    "BATCH_A_ENGINEERING_ORDER",
    "BATCH_A_EXECUTIVE_ORDER",
    "BATCH_A_SECURITY_ORDER",
    "CATALOG_WIDGET_SLUGS",
    "build_engineering_widgets",
    "build_engineering_widgets_from_projection",
    "build_executive_widgets",
    "build_executive_widgets_from_projection",
    "build_security_widgets",
    "build_security_widgets_from_projection",
    "catalog_slug",
    "_reachability_grade",
]
