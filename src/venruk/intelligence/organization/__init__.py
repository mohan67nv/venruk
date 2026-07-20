"""
Organization Intelligence — Team+ tier.

Team-level health and cross-repo pattern propagation.
NEVER individual engineer metrics — team aggregate only.

Gen7 upgrade: replace heuristic health scoring with ML model trained
on team resolution velocity and regression rate history.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal


@dataclass(frozen=True)
class TeamHealthRecord:
    """Team-level metrics ONLY. Never individual engineer metrics."""

    team_id: str
    team_name: str
    repos: list[str]
    health_score: float
    health_trend: Literal["improving", "stable", "degrading"]
    risk_trend: Literal["reducing", "stable", "growing"]
    mean_time_to_fix_hours: float
    regression_rate: float
    recommendation_acceptance_rate: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "team_id": self.team_id,
            "team_name": self.team_name,
            "repos": self.repos,
            "health_score": self.health_score,
            "health_trend": self.health_trend,
            "risk_trend": self.risk_trend,
            "mean_time_to_fix_hours": self.mean_time_to_fix_hours,
            "regression_rate": self.regression_rate,
            "recommendation_acceptance_rate": self.recommendation_acceptance_rate,
        }


@dataclass(frozen=True)
class CrossRepoPropagation:
    """A vulnerability pattern spreading across repos."""

    pattern_id: str
    category: str
    description: str
    affected_repos: list[str]
    propagation_vector: Literal["shared_library", "copy_paste", "team_practice", "unknown"]
    spread_velocity: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "category": self.category,
            "description": self.description,
            "affected_repos": self.affected_repos,
            "propagation_vector": self.propagation_vector,
            "spread_velocity": self.spread_velocity,
        }


@dataclass(frozen=True)
class IndustryBenchmark:
    """Anonymised comparison to fleet peers. No names. No company data."""

    category: str
    your_value: float
    industry_p25: float
    industry_p50: float
    industry_p75: float
    percentile: float
    trend_vs_industry: Literal["outperforming", "in_line", "underperforming"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "your_value": self.your_value,
            "industry_p25": self.industry_p25,
            "industry_p50": self.industry_p50,
            "industry_p75": self.industry_p75,
            "percentile": self.percentile,
            "trend_vs_industry": self.trend_vs_industry,
        }


@dataclass(frozen=True)
class AnomalyRecord:
    """
    Early-warning anomaly: a team's trajectory heading toward an incident.
    Detected before the incident occurs — actionable.
    """

    anomaly_id: str
    team_id: str
    signal: str                               # e.g. "regression_rate spike"
    severity: Literal["critical", "high", "medium", "low"]
    description: str
    recommended_action: str
    detected_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "anomaly_id": self.anomaly_id,
            "team_id": self.team_id,
            "signal": self.signal,
            "severity": self.severity,
            "description": self.description,
            "recommended_action": self.recommended_action,
            "detected_at": self.detected_at,
        }


@dataclass(frozen=True)
class OrgHealthSummary:
    total_teams: int
    healthy_teams: int
    degrading_teams: int
    active_propagations: int
    open_anomalies: int
    fleet_mean_time_to_fix_hours: float
    fleet_fix_rate: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_teams": self.total_teams,
            "healthy_teams": self.healthy_teams,
            "degrading_teams": self.degrading_teams,
            "active_propagations": self.active_propagations,
            "open_anomalies": self.open_anomalies,
            "fleet_mean_time_to_fix_hours": self.fleet_mean_time_to_fix_hours,
            "fleet_fix_rate": self.fleet_fix_rate,
        }


class OrganizationIntelligence:
    """
    Organization intelligence — Team+ tier.

    Gen7 upgrade: wire to fleet materialization store + historical trend data.
    Today: returns fleet-derived team rows when the org store is empty.
    """

    def teams_from_fleet(self, root: Path, org_id: str) -> list[TeamHealthRecord]:
        """Synthesize team-level rows from materialized fleet repos (aggregate only)."""
        from venruk.fleet.materialized_store import MaterializedFleetStore

        repos = MaterializedFleetStore(root).list_repos(org_id)
        if not repos:
            return []

        repo_ids = [repo.repo_id for repo in repos]
        scores = [float(repo.health_score or 0) for repo in repos]
        mean_score = sum(scores) / len(scores) if scores else 0.0
        critical = sum(repo.critical_count for repo in repos)
        trend: Literal["improving", "stable", "degrading"] = (
            "degrading" if critical > 2 else "improving" if mean_score >= 70 else "stable"
        )
        risk: Literal["reducing", "stable", "growing"] = (
            "growing" if critical > 2 else "reducing" if critical == 0 else "stable"
        )
        return [
            TeamHealthRecord(
                team_id=f"{org_id}-platform",
                team_name="Platform engineering",
                repos=repo_ids,
                health_score=round(mean_score, 1),
                health_trend=trend,
                risk_trend=risk,
                mean_time_to_fix_hours=24.0 if critical else 8.0,
                regression_rate=round(critical / max(len(repos), 1), 3),
                recommendation_acceptance_rate=0.72 if mean_score >= 60 else 0.55,
            )
        ]

    def ownership_from_fleet(self, root: Path, org_id: str) -> dict[str, Any]:
        from venruk.fleet.materialized_store import MaterializedFleetStore

        repos = MaterializedFleetStore(root).list_repos(org_id)
        items = [
            {
                "team": org_id,
                "path": repo.repo_id,
                "finding_count": repo.critical_count,
            }
            for repo in repos
        ]
        return {
            "dto_type": "OwnershipDTO",
            "items": items[:12],
            "unowned_hotspots": sum(1 for item in items if item["finding_count"] > 0),
        }

    def health_summary(self, teams: list[TeamHealthRecord]) -> OrgHealthSummary:
        healthy = sum(1 for t in teams if t.health_trend == "improving")
        degrading = sum(1 for t in teams if t.health_trend == "degrading")
        fix_hours = [t.mean_time_to_fix_hours for t in teams if t.mean_time_to_fix_hours > 0]
        fix_rates = [t.recommendation_acceptance_rate for t in teams]
        return OrgHealthSummary(
            total_teams=len(teams),
            healthy_teams=healthy,
            degrading_teams=degrading,
            active_propagations=0,
            open_anomalies=0,
            fleet_mean_time_to_fix_hours=round(sum(fix_hours) / len(fix_hours), 1) if fix_hours else 0.0,
            fleet_fix_rate=round(sum(fix_rates) / len(fix_rates), 3) if fix_rates else 0.0,
        )

    async def get_team_health(self, team_id: str) -> TeamHealthRecord | None:
        return None  # Gen7: query fleet memory store

    async def list_teams(self, *, cursor: str | None = None, limit: int = 20) -> tuple[list[TeamHealthRecord], str | None]:
        return [], None  # Gen7: paginated fleet store query

    async def detect_propagation(self, category: str) -> list[CrossRepoPropagation]:
        return []  # Gen7: cross-repo pattern detection

    async def list_anomalies(self, *, team_id: str | None = None) -> list[AnomalyRecord]:
        return []  # Gen7: anomaly detection from trajectory data

    async def get_industry_benchmark(self, category: str, *, project_root: Path | None = None) -> IndustryBenchmark | None:
        if project_root is None:
            return None
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        peer = OutcomeBenchmarkService(project_root).peer_improvement(
            cohort_key="general|medium|tech",
            metric=category,
            your_value=50.0,
        )
        if not peer.get("available"):
            return None
        improvement = float(peer["improvement_pct"])
        return IndustryBenchmark(
            category=category,
            your_value=50.0,
            industry_p25=improvement * 0.5,
            industry_p50=improvement,
            industry_p75=improvement * 1.5,
            percentile=50.0,
            trend_vs_industry="in_line",
        )
