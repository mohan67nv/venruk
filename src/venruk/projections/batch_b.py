"""Face S7 Batch B — Platform · Fleet · Repository · Executive expansion."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.projections.batch_a import (
    build_engineering_widgets_from_projection,
    build_executive_widgets_from_projection,
    catalog_slug,
)
from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace

BATCH_B_CATALOG_SLUGS: dict[str, str] = {
    "FleetHealthWidget": "fleet-health",
    "PipelineHealthWidget": "pipeline-health",
    "DeploymentHealthWidget": "deployment-health",
    "RepositoryRankingWidget": "repository-ranking",
    "PortfolioTrendWidget": "portfolio-trend",
    "BenchmarkAgainstFleetWidget": "benchmark-against-fleet",
    "OutcomePeerBenchmarkWidget": "outcome-peer-benchmark",
    "LanguageDistributionWidget": "language-distribution",
    "DependencyGraphWidget": "dependency-graph",
    "OwnershipWidget": "ownership",
    "StatusWidget": "status-gate",
    "MilestoneProgressWidget": "milestone-progress",
    "RecommendationCardWidget": "recommendation-card",
}

BATCH_B_PLATFORM_ORDER: tuple[str, ...] = (
    "FleetHealthWidget",
    "PipelineHealthWidget",
    "DeploymentHealthWidget",
    "RepositoryRankingWidget",
    "ComplianceWidget",
    "PortfolioTrendWidget",
)

BATCH_B_FLEET_ORDER: tuple[str, ...] = (
    "FleetHealthWidget",
    "RepositoryRankingWidget",
    "PortfolioTrendWidget",
    "BenchmarkAgainstFleetWidget",
    "OutcomePeerBenchmarkWidget",
    "LanguageDistributionWidget",
)

BATCH_B_REPOSITORY_ORDER: tuple[str, ...] = (
    "EngineeringBriefWidget",
    "HotspotWidget",
    "DependencyGraphWidget",
    "OwnershipWidget",
    "TrendChartWidget",
    "TechnicalDebtWidget",
)

BATCH_B_EXECUTIVE_ORDER: tuple[str, ...] = (
    "ExecutiveSummaryWidget",
    "ExecutiveKPIStripWidget",
    "FleetHealthWidget",
    "StatusWidget",
    "ExecutiveRiskPostureWidget",
    "MilestoneProgressWidget",
    "ComplianceWidget",
    "PortfolioTrendWidget",
    "ExecutiveDecisionsWidget",
    "RecommendationCardWidget",
)


def _fleet(ws: EngineeringWorkspace) -> dict[str, Any]:
    if ws.fleet is None:
        return {}
    return ws.fleet.to_dict()


def _portfolio(ws: EngineeringWorkspace) -> dict[str, Any]:
    if ws.portfolio is None:
        return {}
    return ws.portfolio.to_dict()


def _fleet_health_dto(projection: EngineeringProjection, ws: EngineeringWorkspace) -> dict[str, Any]:
    fleet = _fleet(ws)
    portfolio = _portfolio(ws)
    ctx = projection.workspace
    return {
        "dto_type": "FleetHealthDTO",
        "repository_count": fleet.get("repository_count", 1),
        "active_repositories": fleet.get("active_repositories", 1),
        "stale_repositories": fleet.get("stale_repositories", 0),
        "average_score": portfolio.get("average_score", ctx.overall_score),
        "blocked_count": fleet.get("blocked_count", ctx.blocked_recommendations),
        "health_status": ctx.health_status,
    }


def _repository_ranking_dto(projection: EngineeringProjection, ws: EngineeringWorkspace) -> dict[str, Any]:
    ctx = projection.workspace
    repo = projection.repo_id
    items = [
        {
            "repo_id": repo,
            "grade": ctx.grade,
            "score": ctx.overall_score,
            "finding_count": ctx.finding_count,
        }
    ]
    portfolio = _portfolio(ws)
    if portfolio.get("total_repositories", 0) > 1:
        items.append(
            {
                "repo_id": f"{portfolio.get('organization_id', 'org')} (fleet avg)",
                "grade": "—",
                "score": portfolio.get("average_score", ctx.overall_score),
                "finding_count": ctx.finding_count,
            }
        )
    return {"dto_type": "RepositoryRankingDTO", "items": items, "count": len(items)}


def _portfolio_trend_dto(projection: EngineeringProjection, intel_risk: dict[str, Any]) -> dict[str, Any]:
    series = intel_risk.get("risk_trends", {}).get("series", [])
    if not series:
        eng = projection.intelligence.engineering.get("engineering_momentum", {})
        series = eng.get("series", [])
    return {
        "dto_type": "PortfolioTrendDTO",
        "label": "Portfolio risk trend",
        "points": series,
        "trend": projection.intelligence.engineering.get("engineering_momentum", {}).get("trend", "stable"),
    }


def _dependency_graph_dto(projection: EngineeringProjection) -> dict[str, Any]:
    nodes = [
        {"id": projection.repo_id, "label": projection.repo_id, "findings": projection.workspace.finding_count}
    ]
    for item in projection.workspace.hotspot_files[:5]:
        nodes.append(
            {"id": item["path"], "label": item["path"], "findings": item["finding_count"]}
        )
    return {
        "dto_type": "DependencyGraphDTO",
        "nodes": nodes,
        "edge_count": max(0, len(nodes) - 1),
    }


def _ownership_dto(projection: EngineeringProjection) -> dict[str, Any]:
    owners = [
        {"team": "default", "path": item["path"], "finding_count": item["finding_count"]}
        for item in projection.workspace.hotspot_files[:6]
    ]
    return {
        "dto_type": "OwnershipDTO",
        "items": owners,
        "unowned_hotspots": len(owners),
    }


def _status_gate_dto(projection: EngineeringProjection) -> dict[str, Any]:
    ctx = projection.workspace
    return {
        "dto_type": "GateStatusDTO",
        "status": ctx.health_status,
        "blocked": ctx.blocked_recommendations,
        "approval_required": ctx.approval_required,
        "ready": ctx.blocked_recommendations == 0,
    }


def _milestone_progress_dto(projection: EngineeringProjection) -> dict[str, Any]:
    delivery = projection.intelligence.delivery
    return {
        "dto_type": "MilestoneProgressDTO",
        "completion_pct": delivery.get("release_readiness_pct", 0),
        "blocked_items": projection.workspace.blocked_recommendations,
        "projected_status": projection.workspace.health_status,
    }


def _recommendation_card_dto(projection: EngineeringProjection) -> dict[str, Any]:
    items = list(projection.workspace.decision_items[:1])
    top = items[0] if items else {"title": "No open recommendations", "priority": "—", "severity": "low"}
    return {"dto_type": "RecommendationCardDTO", "item": top}


def _widget(catalog_name: str, wtype: WidgetType, data: dict[str, Any]) -> WidgetDTO:
    slug = BATCH_B_CATALOG_SLUGS.get(catalog_name) or catalog_slug(catalog_name)
    return WidgetDTO(wtype, slug, data)


def _platform_widget(
    catalog_name: str,
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> WidgetDTO | None:
    ctx = projection.workspace
    fleet = _fleet(ws)
    risk = projection.intelligence.risk

    if catalog_name == "FleetHealthWidget":
        return _widget(catalog_name, WidgetType.KPI, _fleet_health_dto(projection, ws))
    if catalog_name == "PipelineHealthWidget":
        return _widget(
            catalog_name,
            WidgetType.KPI,
            {
                "dto_type": "PipelineHealthDTO",
                "specialist_runs": fleet.get("specialist_runs", 0),
                "policy_evaluations": fleet.get("policy_evaluations", 0),
                "success_rate_pct": 100 if ctx.finding_count == 0 else max(50, 100 - ctx.critical_count * 5),
            },
        )
    if catalog_name == "DeploymentHealthWidget":
        return _widget(
            catalog_name,
            WidgetType.KPI,
            {
                "dto_type": "DeploymentHealthDTO",
                "status": ctx.health_status,
                "blocked_deployments": ctx.blocked_recommendations,
                "approval_pending": ctx.approval_required,
            },
        )
    if catalog_name == "RepositoryRankingWidget":
        return _widget(catalog_name, WidgetType.TABLE, _repository_ranking_dto(projection, ws))
    if catalog_name == "PortfolioTrendWidget":
        return _widget(catalog_name, WidgetType.TREND, _portfolio_trend_dto(projection, risk))
    return None


def _fleet_widget(
    catalog_name: str,
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> WidgetDTO | None:
    ctx = projection.workspace
    fleet = _fleet(ws)
    risk = projection.intelligence.risk

    if catalog_name == "FleetHealthWidget":
        return _widget(catalog_name, WidgetType.KPI, _fleet_health_dto(projection, ws))
    if catalog_name == "RepositoryRankingWidget":
        return _widget(catalog_name, WidgetType.TABLE, _repository_ranking_dto(projection, ws))
    if catalog_name == "PortfolioTrendWidget":
        return _widget(catalog_name, WidgetType.TREND, _portfolio_trend_dto(projection, risk))
    if catalog_name == "BenchmarkAgainstFleetWidget":
        portfolio = _portfolio(ws)
        avg = portfolio.get("average_score", ctx.overall_score)
        return _widget(
            catalog_name,
            WidgetType.KPI,
            {
                "dto_type": "FleetBenchmarkDTO",
                "repo_score": ctx.overall_score,
                "fleet_average": avg,
                "delta": round(ctx.overall_score - float(avg), 1),
                "grade": ctx.grade,
            },
        )
    if catalog_name == "OutcomePeerBenchmarkWidget":
        import os
        from pathlib import Path

        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        root = Path(os.environ.get("VENRUK_PROJECT_ROOT", "."))
        peer = OutcomeBenchmarkService(root).peer_improvement(
            cohort_key="general|medium|tech",
            metric="health_score",
            your_value=ctx.overall_score,
        )
        return _widget(
            catalog_name,
            WidgetType.KPI,
            {
                "dto_type": "OutcomePeerBenchmarkDTO",
                "available": peer.get("available", False),
                "headline": peer.get("headline", ""),
                "improvement_pct": peer.get("improvement_pct", 0.0),
                "peer_count": peer.get("peer_count", 0),
                "your_value": ctx.overall_score,
                "cohort_key": peer.get("cohort_key", ""),
            },
        )
    if catalog_name == "LanguageDistributionWidget":
        repo_intel = projection.intelligence.repository
        languages = repo_intel.get("languages", {})
        if not languages:
            languages = {"python": ctx.finding_count}
        items = [{"language": k, "share_pct": v} for k, v in list(languages.items())[:8]]
        return _widget(
            catalog_name,
            WidgetType.CHART,
            {"dto_type": "LanguageDistributionDTO", "items": items, "count": len(items)},
        )
    return None


def _executive_extra_widget(
    catalog_name: str,
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> WidgetDTO | None:
    if catalog_name in {"FleetHealthWidget", "StatusWidget", "MilestoneProgressWidget", "PortfolioTrendWidget", "RecommendationCardWidget"}:
        if catalog_name == "FleetHealthWidget":
            return _widget(catalog_name, WidgetType.KPI, _fleet_health_dto(projection, ws))
        if catalog_name == "StatusWidget":
            return _widget(catalog_name, WidgetType.KPI, _status_gate_dto(projection))
        if catalog_name == "MilestoneProgressWidget":
            return _widget(catalog_name, WidgetType.KPI, _milestone_progress_dto(projection))
        if catalog_name == "PortfolioTrendWidget":
            return _widget(catalog_name, WidgetType.TREND, _portfolio_trend_dto(projection, projection.intelligence.risk))
        if catalog_name == "RecommendationCardWidget":
            return _widget(catalog_name, WidgetType.RECOMMENDATION, _recommendation_card_dto(projection))
    return None


def build_platform_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_security_widgets_from_projection

    shared = {w.id: w for w in build_security_widgets_from_projection(projection)}
    out: list[WidgetDTO] = []
    for name in BATCH_B_PLATFORM_ORDER:
        if name == "ComplianceWidget":
            w = shared.get("compliance")
            if w:
                out.append(w)
            continue
        w = _platform_widget(name, projection, ws)
        if w:
            out.append(w)
    return tuple(out)


def build_fleet_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    out: list[WidgetDTO] = []
    for name in BATCH_B_FLEET_ORDER:
        w = _fleet_widget(name, projection, ws)
        if w:
            out.append(w)
    return tuple(out)


def build_repository_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    eng = {w.id: w for w in build_engineering_widgets_from_projection(projection)}
    slug_map = {
        "EngineeringBriefWidget": "engineering-brief",
        "HotspotWidget": "hotspot",
        "TrendChartWidget": "trend-chart",
        "TechnicalDebtWidget": "technical-debt",
    }
    out: list[WidgetDTO] = []
    for name in BATCH_B_REPOSITORY_ORDER:
        if name in slug_map:
            w = eng.get(slug_map[name])
            if w:
                out.append(w)
            continue
        if name == "DependencyGraphWidget":
            out.append(_widget(name, WidgetType.CHART, _dependency_graph_dto(projection)))
        elif name == "OwnershipWidget":
            out.append(_widget(name, WidgetType.TABLE, _ownership_dto(projection)))
    return tuple(out)


def milestone_progress_dto(projection: EngineeringProjection) -> dict[str, Any]:
    return _milestone_progress_dto(projection)


def portfolio_trend_dto(projection: EngineeringProjection, intel_risk: dict[str, Any]) -> dict[str, Any]:
    return _portfolio_trend_dto(projection, intel_risk)


def fleet_catalog_widget(
    catalog_name: str,
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> WidgetDTO | None:
    return _fleet_widget(catalog_name, projection, ws)


def platform_catalog_widget(
    catalog_name: str,
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> WidgetDTO | None:
    return _platform_widget(catalog_name, projection, ws)


def build_executive_batch_b_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_security_widgets_from_projection

    base = {w.id: w for w in build_executive_widgets_from_projection(projection)}
    compliance = next(
        (w for w in build_security_widgets_from_projection(projection) if w.id == "compliance"),
        None,
    )
    slug_map = {
        "ExecutiveSummaryWidget": "executive-summary",
        "ExecutiveKPIStripWidget": "executive-kpi-strip",
        "ExecutiveRiskPostureWidget": "executive-risk-posture",
        "ExecutiveDecisionsWidget": "executive-decisions",
    }
    out: list[WidgetDTO] = []
    for name in BATCH_B_EXECUTIVE_ORDER:
        if name == "ComplianceWidget":
            if compliance:
                out.append(compliance)
            continue
        if name in slug_map:
            w = base.get(slug_map[name])
            if w:
                out.append(w)
            continue
        w = _executive_extra_widget(name, projection, ws)
        if w:
            out.append(w)
    return tuple(out)
