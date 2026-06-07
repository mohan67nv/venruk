"""
Organization Intelligence — Team+ tier.

Team-level health and cross-repo pattern propagation.
NEVER individual engineer metrics — team aggregate only.

Gen7 upgrade: replace heuristic health scoring with ML model trained
on team resolution velocity and regression rate history.
"""
from __future__ import annotations

from dataclasses import dataclass, field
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


class OrganizationIntelligence:
    """
    Organization intelligence stub — Team+ tier.

    Gen7 upgrade: wire to fleet materialization store + historical trend data.
    Today: stubs that return empty/default data.
    """

    async def get_team_health(self, team_id: str) -> TeamHealthRecord | None:
        return None  # Gen7: query fleet memory store

    async def detect_propagation(self, category: str) -> list[CrossRepoPropagation]:
        return []  # Gen7: cross-repo pattern detection

    async def get_industry_benchmark(self, category: str) -> IndustryBenchmark | None:
        return None  # Gen7: anonymised fleet comparison
