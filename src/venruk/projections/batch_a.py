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


def _engineering_brief_payload(projection: EngineeringProjection) -> dict[str, Any]:
    """Narrative stand-up brief — answers the 30-second benchmark without clicks."""
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    brief = eng.get("engineering_brief", {})
    top_item = ctx.decision_items[0] if ctx.decision_items else {}
    # Use severity-sorted top item
    sorted_items = sorted(ctx.decision_items, key=_severity_rank)
    top_item = sorted_items[0] if sorted_items else {}
    top_decision = projection.decisions[0] if projection.decisions else {}
    top_option = (top_decision.get("options") or [{}])[0] if top_decision else {}

    if ctx.critical_count:
        opening = (
            f"This morning, {projection.repo_id} has {ctx.critical_count} critical "
            f"finding{'s' if ctx.critical_count != 1 else ''} that require immediate attention before release."
        )
        priority_reason = "Critical exposure can block release and widen blast radius if deferred."
    elif ctx.blocked_recommendations:
        opening = (
            f"Release readiness is blocked on {ctx.blocked_recommendations} governed "
            f"recommendation{'s' if ctx.blocked_recommendations != 1 else ''} — clear those first."
        )
        priority_reason = "Policy gates are holding the release window open."
    elif ctx.finding_count:
        opening = (
            f"{projection.repo_id} is in {ctx.health_status} health with {ctx.finding_count} open "
            f"findings — start with the highest-value item in the Decision Queue."
        )
        priority_reason = "Open findings still outweigh the current health grade."
    else:
        opening = (
            f"{projection.repo_id} looks clear after the latest scan — keep an eye on drift "
            f"and review the Decision Queue before the next release."
        )
        priority_reason = "No open findings; maintain readiness before the next change lands."

    why = (
        f"That matters because risk is {ctx.risk_classification} and repository health is "
        f"{ctx.grade} ({ctx.overall_score:.0f}/100)."
    )

    # Build a compact next-action label: "Fix <title> — effort XS · confidence high"
    top_title = top_item.get("title") or (top_option.get("title") if top_option else None) or ""
    finding_id = top_item.get("finding_id") or ""
    effort = str(top_item.get("effort_band") or "").upper() or "XS"
    conf_raw = float(top_item.get("confidence") or 0.9)
    confidence_label = "high" if conf_raw >= 0.85 else ("medium" if conf_raw >= 0.65 else "low")

    if top_title:
        next_action = f"Fix {top_title} — effort {effort} · confidence {confidence_label}"
    else:
        next_action = "Review the Decision Queue once new scan findings arrive."

    fix_command = str(top_item.get("command") or "")

    # body contains ONLY the supporting context lines — never next_action (it has its own bar)
    body = [why]

    # Time-aware kicker — produced_at carries the hour when the projection was built.
    kicker = "Engineering brief"
    try:
        from datetime import datetime, timezone
        ts = datetime.now(tz=timezone.utc)
        hour = ts.hour
        if 5 <= hour < 12:
            kicker = "Morning brief"
        elif 12 <= hour < 17:
            kicker = "Afternoon brief"
        elif 17 <= hour < 21:
            kicker = "Evening brief"
        else:
            kicker = "Night brief"
    except Exception:
        pass

    return {
        "dto_type": "EngineeringBriefDTO",
        "headline": opening,
        "body": body,
        "kicker": kicker,
        "narrative": " ".join([opening, why, next_action]),
        "next_action": next_action,
        "priority_reason": priority_reason,
        "fix_command": fix_command,
        "repo_id": projection.repo_id,
        "finding_count": ctx.finding_count,
        "health_status": ctx.health_status,
        "last_scan_at": projection.produced_at,
        "source": brief.get("source", "deterministic-v1"),
    }


def _reachability_grade(reach: dict[str, Any]) -> str:
    coverage = float(reach.get("coverage_pct", 0.0) or 0.0)
    reachable = int(reach.get("reachable_findings", 0) or 0)
    if reachable > 0 and coverage >= 50:
        return "high"
    if reachable > 0:
        return "medium"
    return "low"


_SEVERITY_RANK: dict[str, int] = {
    "blocker": 0,
    "critical": 1,
    "high": 2,
    "medium": 3,
    "low": 4,
}


def _severity_rank(item: dict[str, Any]) -> int:
    sev = str(item.get("severity", "medium")).lower()
    return _SEVERITY_RANK.get(sev, 3)


def build_engineering_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    risk = projection.intelligence.risk
    decisions = sorted(ctx.decision_items, key=_severity_rank)[:5]
    # Inject command into each comparative decision and sort by severity then risk_score
    raw_comparative = sorted(
        projection.decisions,
        key=lambda d: _SEVERITY_RANK.get(str(d.get("severity", "medium")).lower(), 3),
    )
    comparative = []
    for d in raw_comparative:
        d_copy = dict(d)
        fid = d_copy.get("finding_id", "")
        if fid and projection.scan_id and not d_copy.get("command"):
            d_copy["command"] = f"venruk fix --scan {projection.scan_id} --finding {fid}"
        comparative.append(d_copy)
    all_recommendations = sorted(ctx.decision_items, key=_severity_rank)
    debt = eng.get("technical_debt_summary", {})
    momentum = eng.get("engineering_momentum", {})
    series = risk.get("risk_trends", {}).get("series") or [
        {"at": projection.produced_at or "now", "value": ctx.overall_score}
    ]

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "engineering-brief",
            _engineering_brief_payload(projection),
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "decision-queue",
            {
                "dto_type": "DecisionQueueDTO",
                "items": decisions,
                "decisions": comparative,
                "count": len(comparative) or len(decisions),
                "scan_id": projection.scan_id or "",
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


def build_executive_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_executive_widgets_from_projection(build_engineering_projection(ws, intel))
