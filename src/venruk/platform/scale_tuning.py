"""P6-15 — scale production tuning from pilot feedback."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class ScaleTuningRecommendation:
    area: str
    signal: str
    action: str
    priority: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "area": self.area,
            "signal": self.signal,
            "action": self.action,
            "priority": self.priority,
        }


def tune_from_pilot_feedback(
    *,
    repo_count: int,
    scan_p95_ms: float,
    fleet_staleness_hours: float = 0.0,
    compose_p95_ms: float = 0.0,
) -> dict[str, Any]:
    """Return tuning recommendations from design-partner pilot metrics."""
    recommendations: list[ScaleTuningRecommendation] = []

    if repo_count >= 500:
        recommendations.append(
            ScaleTuningRecommendation(
                area="store",
                signal=f"{repo_count} repos in fleet",
                action="Enable org store sharding partitions (P6-5)",
                priority="high",
            )
        )
    if scan_p95_ms > 300_000:
        recommendations.append(
            ScaleTuningRecommendation(
                area="scan",
                signal=f"scan p95={scan_p95_ms:.0f}ms",
                action="Enable incremental scan cache + hot findings index (P6-2)",
                priority="high",
            )
        )
    if fleet_staleness_hours > 2.0:
        recommendations.append(
            ScaleTuningRecommendation(
                area="fleet",
                signal=f"staleness={fleet_staleness_hours:.1f}h",
                action="Tighten snapshot scheduler cadence to hourly (Enterprise)",
                priority="medium",
            )
        )
    if compose_p95_ms > 500.0:
        recommendations.append(
            ScaleTuningRecommendation(
                area="experience",
                signal=f"compose p95={compose_p95_ms:.0f}ms",
                action="Review adaptive composition cache TTL + tier gate",
                priority="medium",
            )
        )
    if not recommendations:
        recommendations.append(
            ScaleTuningRecommendation(
                area="baseline",
                signal="pilot within SLO",
                action="Maintain current P6-2/P6-3/P6-5 configuration",
                priority="low",
            )
        )

    return {
        "schema": "scale-tuning/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-15",
        "repo_count": repo_count,
        "scan_p95_ms": scan_p95_ms,
        "recommendation_count": len(recommendations),
        "recommendations": [item.to_dict() for item in recommendations],
        "status": "passed",
    }
