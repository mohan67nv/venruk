"""Dashboard platform — consumes EngineeringWorkspace only."""
from __future__ import annotations

from typing import Any

from venruk.workspace.models import (
    DashboardKind,
    DashboardModel,
    EngineeringWorkspace,
    FleetStatistics,
    HealthSnapshot,
    PortfolioSnapshot,
    RepositorySummary,
)
from venruk.workflow.models import Review


def build_dashboard_models(
    *,
    repo_summary: RepositorySummary,
    health: HealthSnapshot,
    fleet: FleetStatistics | None,
    portfolio: PortfolioSnapshot | None,
    review: Review | None,
    finding_count: int,
    recommendation_count: int,
) -> tuple[DashboardModel, ...]:
    """Build all dashboard views from workspace aggregates."""
    return (
        _executive_dashboard(repo_summary, health, portfolio, fleet),
        _engineering_dashboard(repo_summary, health, review, recommendation_count),
        _security_dashboard(repo_summary, health, review, finding_count),
        _platform_dashboard(fleet, recommendation_count),
        _fleet_dashboard(fleet, portfolio),
        _repository_dashboard(repo_summary, health, review),
    )


def render_dashboard(workspace: EngineeringWorkspace, kind: DashboardKind) -> dict[str, Any]:
    for dash in workspace.dashboards:
        if dash.kind == kind:
            return dash.to_dict()
    raise KeyError(f"No dashboard registered for {kind.value}")


def _executive_dashboard(
    repo: RepositorySummary,
    health: HealthSnapshot,
    portfolio: PortfolioSnapshot | None,
    fleet: FleetStatistics | None,
) -> DashboardModel:
    widgets = [
        {"type": "cto_score", "score": repo.overall_score, "grade": repo.grade},
        {"type": "health_status", "status": health.status},
        {"type": "risk", "classification": health.risk_classification},
    ]
    if portfolio:
        widgets.append(
            {
                "type": "portfolio",
                "total_repositories": portfolio.total_repositories,
                "active": portfolio.active_repositories,
            }
        )
    if fleet:
        widgets.append({"type": "fleet_size", "repositories": fleet.repository_count})
    return DashboardModel(
        kind=DashboardKind.EXECUTIVE,
        title="Executive Dashboard",
        widgets=tuple(widgets),
    )


def _engineering_dashboard(
    repo: RepositorySummary,
    health: HealthSnapshot,
    review: Review | None,
    recommendation_count: int,
) -> DashboardModel:
    return DashboardModel(
        kind=DashboardKind.ENGINEERING,
        title="Engineering Dashboard",
        widgets=(
            {"type": "findings", "count": repo.finding_count},
            {"type": "recommendations", "count": recommendation_count},
            {"type": "review_status", "status": review.status.value if review else "none"},
            {"type": "approval_required", "count": health.approval_required},
        ),
    )


def _security_dashboard(
    repo: RepositorySummary,
    health: HealthSnapshot,
    review: Review | None,
    finding_count: int,
) -> DashboardModel:
    return DashboardModel(
        kind=DashboardKind.SECURITY,
        title="Security Dashboard",
        widgets=(
            {"type": "critical", "count": repo.critical_count},
            {"type": "high", "count": repo.high_count},
            {"type": "blocked", "count": health.blocked_recommendations},
            {"type": "findings", "count": finding_count},
            {"type": "review_id", "id": review.review_id if review else None},
        ),
    )


def _platform_dashboard(
    fleet: FleetStatistics | None,
    recommendation_count: int,
) -> DashboardModel:
    widgets: list[dict[str, Any]] = [
        {"type": "recommendations", "count": recommendation_count},
    ]
    if fleet:
        widgets.extend(
            [
                {"type": "specialist_runs", "count": fleet.specialist_runs},
                {"type": "policy_evaluations", "count": fleet.policy_evaluations},
                {"type": "rule_packs", "count": fleet.rule_pack_count},
            ]
        )
    return DashboardModel(
        kind=DashboardKind.PLATFORM,
        title="Platform Dashboard",
        widgets=tuple(widgets),
    )


def _fleet_dashboard(
    fleet: FleetStatistics | None,
    portfolio: PortfolioSnapshot | None,
) -> DashboardModel:
    widgets: list[dict[str, Any]] = []
    if fleet:
        widgets = [
            {"type": "repositories", "count": fleet.repository_count},
            {"type": "active", "count": fleet.active_repositories},
            {"type": "stale", "count": fleet.stale_repositories},
            {"type": "reviews", "count": fleet.review_count},
            {"type": "recommendation_trends", "count": fleet.recommendation_count},
            {"type": "governance_blocked", "count": fleet.blocked_count},
            {"type": "specialist_activity", "count": fleet.specialist_runs},
            {"type": "rule_pack_usage", "count": fleet.rule_pack_count},
        ]
    if portfolio:
        widgets.append({"type": "organization", "id": portfolio.organization_id})
    return DashboardModel(
        kind=DashboardKind.FLEET,
        title="Fleet Dashboard",
        widgets=tuple(widgets),
    )


def _repository_dashboard(
    repo: RepositorySummary,
    health: HealthSnapshot,
    review: Review | None,
) -> DashboardModel:
    return DashboardModel(
        kind=DashboardKind.REPOSITORY,
        title="Repository Dashboard",
        widgets=(
            {"type": "repo_id", "id": repo.repo_id},
            {"type": "scan_id", "id": repo.scan_id},
            {"type": "grade", "value": repo.grade},
            {"type": "score", "value": repo.overall_score},
            {"type": "health", "status": health.status},
            {"type": "review", "id": review.review_id if review else None},
        ),
    )
