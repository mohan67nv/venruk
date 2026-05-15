"""Face S5 Batch A — catalog widget DTO builders (Engineering hero + Security core)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.intelligence.services.serialization import recommendation_action_item
from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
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


def _finding_category(finding: Any) -> str:
    category = getattr(finding, "category", None)
    if category is None:
        return ""
    return str(getattr(category, "value", category)).lower()


def _finding_severity(finding: Any) -> str:
    severity = getattr(finding, "severity", None)
    if severity is None:
        return "medium"
    return str(getattr(severity, "value", severity)).lower()


def _decision_items(workspace: EngineeringWorkspace, *, limit: int = 5) -> list[dict[str, Any]]:
    return [recommendation_action_item(r) for r in workspace.recommendations[:limit]]


def _count_findings_by_category(workspace: EngineeringWorkspace, *categories: str) -> int:
    wanted = {c.lower() for c in categories}
    return sum(1 for f in workspace.findings if _finding_category(f) in wanted)


def _hotspot_files(workspace: EngineeringWorkspace, *, limit: int = 5) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for finding in workspace.findings:
        location = getattr(finding, "location", None)
        path = getattr(location, "file_path", None) if location else None
        if not path:
            continue
        counts[str(path)] = counts.get(str(path), 0) + 1
    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    return [{"path": path, "finding_count": count} for path, count in ranked[:limit]]


def _indicator_strip(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> list[dict[str, Any]]:
    repo = ws.repository_summary
    momentum = intel.engineering.engineering_momentum
    trend = momentum.get("trend", "stable")
    trend_arrow = "►" if trend == "stable" else ("▲" if trend == "up" else "▼")
    return [
        {
            "name": "Open findings",
            "value": str(repo.finding_count),
            "trend": trend_arrow,
            "severity": "critical" if repo.critical_count else ("warn" if repo.high_count else "good"),
            "explanation": f"{repo.critical_count} critical and {repo.high_count} high severity findings.",
        },
        {
            "name": "Critical exposure",
            "value": str(repo.critical_count),
            "trend": "►",
            "severity": "critical" if repo.critical_count else "good",
            "explanation": "Count of critical-severity findings requiring immediate attention.",
        },
        {
            "name": "Repository health",
            "value": f"{repo.grade} ({repo.overall_score:.1f})",
            "trend": trend_arrow,
            "severity": "good" if repo.overall_score >= 75 else "warn",
            "explanation": "Composite score — one named indicator, not the page hero.",
        },
        {
            "name": "Release readiness",
            "value": ws.health.status,
            "trend": "►",
            "severity": "critical" if ws.health.blocked_recommendations else "warn",
            "explanation": (
                f"{ws.health.blocked_recommendations} blocked · "
                f"{ws.health.approval_required} awaiting approval."
            ),
        },
    ]


def build_engineering_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    repo = ws.repository_summary
    eng = intel.engineering
    rec = intel.recommendations
    risk = intel.risk
    decisions = _decision_items(ws)
    all_recommendations = [recommendation_action_item(r) for r in ws.recommendations[:12]]
    debt = eng.technical_debt_summary
    momentum = eng.engineering_momentum
    series = risk.risk_trends.get("series") or [
        {"at": ws.produced_at.isoformat() if ws.produced_at else "now", "value": repo.overall_score}
    ]

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "engineering-brief",
            {
                "dto_type": "EngineeringBriefDTO",
                "headline": eng.engineering_brief.get("headline", f"Repository {repo.repo_id}"),
                "body": [
                    f"{repo.finding_count} open findings across the repository.",
                    f"Health status: {ws.health.status} · risk {ws.health.risk_classification}.",
                ],
                "repo_id": repo.repo_id,
                "finding_count": repo.finding_count,
                "health_status": ws.health.status,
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
                "classification": risk.risk_delta.get("classification", ws.health.risk_classification),
                "risk_score": risk.risk_delta.get("risk_score", 0),
                "introduced": risk.risk_delta.get("introduced", 0),
                "fixed": risk.risk_delta.get("fixed", 0),
                "regressed": risk.risk_delta.get("regressed", 0),
                "since": risk.risk_delta.get("since", "last scan"),
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "indicator-strip",
            {
                "dto_type": "IndicatorStripDTO",
                "indicators": _indicator_strip(ws, intel),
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
                "score": momentum.get("score", repo.overall_score),
            },
        ),
        WidgetDTO(
            WidgetType.CHART,
            "technical-debt",
            {
                "dto_type": "TechnicalDebtDTO",
                "finding_count": debt.get("finding_count", repo.finding_count),
                "by_severity": debt.get("by_severity", {}),
            },
        ),
        WidgetDTO(
            WidgetType.SUMMARY,
            "architecture-health",
            {
                "dto_type": "ArchitectureHealthDTO",
                **eng.architecture_summary,
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "benchmark",
            {
                "dto_type": "BenchmarkDTO",
                "score": repo.overall_score,
                "grade": repo.grade,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "hotspot",
            {
                "dto_type": "HotspotDTO",
                "items": _hotspot_files(ws),
                "finding_count": repo.finding_count,
            },
        ),
    )


def build_security_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    repo = ws.repository_summary
    reach = intel.risk.reachability_summary
    dependency_count = _count_findings_by_category(ws, "dependency", "supply_chain")
    secret_count = _count_findings_by_category(ws, "secret")
    security_count = _count_findings_by_category(ws, "security")
    high_critical = repo.critical_count + repo.high_count
    blocked_policies = sum(
        1
        for result in ws.policy_results
        if str(getattr(getattr(result, "verdict", None), "value", getattr(result, "verdict", ""))).lower()
        in {"block", "require_approval"}
    )

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "security-brief",
            {
                "dto_type": "SecurityBriefDTO",
                "headline": f"Security posture — {repo.critical_count} critical · {repo.high_count} high",
                "body": [
                    f"{len(ws.findings)} total findings · {reach.get('reachable_findings', 0)} reachable.",
                    f"Risk classification: {ws.health.risk_classification}.",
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
                "critical": repo.critical_count,
                "high": repo.high_count,
                "medium": max(0, repo.finding_count - high_critical),
                "total": len(ws.findings),
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "dependency-risk",
            {
                "dto_type": "DependencyRiskDTO",
                "count": dependency_count,
                "severity": "critical" if dependency_count and repo.critical_count else "warn",
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "secret-detection",
            {
                "dto_type": "SecretDetectionDTO",
                "count": secret_count,
                "blocked": ws.health.blocked_recommendations,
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
                "security_findings": security_count,
                "total_findings": len(ws.findings),
                "risk_classification": ws.health.risk_classification,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "compliance",
            {
                "dto_type": "ComplianceDTO",
                "policy_results": len(ws.policy_results),
                "blocked_policies": blocked_policies,
                "approval_required": ws.health.approval_required,
            },
        ),
    )
