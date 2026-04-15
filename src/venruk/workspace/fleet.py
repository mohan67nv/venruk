"""Fleet and portfolio aggregation for EngineeringWorkspace."""
from __future__ import annotations

from pathlib import Path

from venruk.workspace.models import FleetStatistics, PortfolioSnapshot


def build_portfolio_snapshot(
    project_root: Path,
    organization_id: str,
    *,
    overall_score: float,
) -> PortfolioSnapshot | None:
    try:
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry

        path = default_registry_path(project_root)
        if not path.exists():
            return PortfolioSnapshot(
                organization_id=organization_id,
                total_repositories=1,
                active_repositories=1,
                stale_repositories=0,
                average_score=overall_score,
            )
        fabric = load_fleet_registry(path)
        summary = fabric.summary()
        return PortfolioSnapshot(
            organization_id=summary.get("organization_id", organization_id),
            total_repositories=int(summary.get("total_repositories", 0)),
            active_repositories=int(summary.get("active_repos", 0)),
            stale_repositories=int(summary.get("stale_repos", 0)),
            average_score=overall_score,
        )
    except Exception:
        return None


def build_fleet_statistics(
    project_root: Path,
    *,
    recommendation_count: int,
    blocked_count: int,
    specialist_runs: int,
    policy_evaluations: int,
) -> FleetStatistics | None:
    try:
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry

        path = default_registry_path(project_root)
        if not path.exists():
            return FleetStatistics(
                repository_count=1,
                active_repositories=1,
                stale_repositories=0,
                review_count=0,
                recommendation_count=recommendation_count,
                blocked_count=blocked_count,
                policy_evaluations=policy_evaluations,
                specialist_runs=specialist_runs,
                rule_pack_count=0,
            )
        fabric = load_fleet_registry(path)
        summary = fabric.summary()
        return FleetStatistics(
            repository_count=int(summary.get("total_repositories", 0)),
            active_repositories=int(summary.get("active_repos", 0)),
            stale_repositories=int(summary.get("stale_repos", 0)),
            review_count=0,
            recommendation_count=recommendation_count,
            blocked_count=blocked_count,
            policy_evaluations=policy_evaluations,
            specialist_runs=specialist_runs,
            rule_pack_count=0,
        )
    except Exception:
        return None
