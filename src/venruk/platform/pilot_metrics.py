"""Design partner pilot metrics — P8-S4 / MRP-13."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PilotMetrics:
    """POC success metrics from PILOT_LAUNCH.md / ES12."""

    organization: str
    pilot_weeks: int
    pr_review_fatigue_delta_pct: float
    developer_nps: float
    fleet_repos_connected: int
    false_positive_delta_vs_baseline_pct: float
    dashboard_replaces_quarterly_review: bool
    day_30_governance_signal: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "pilot-metrics/1.0",
            "organization": self.organization,
            "pilot_weeks": self.pilot_weeks,
            "pr_review_fatigue_delta_pct": self.pr_review_fatigue_delta_pct,
            "developer_nps": self.developer_nps,
            "fleet_repos_connected": self.fleet_repos_connected,
            "false_positive_delta_vs_baseline_pct": self.false_positive_delta_vs_baseline_pct,
            "dashboard_replaces_quarterly_review": self.dashboard_replaces_quarterly_review,
            "day_30_governance_signal": self.day_30_governance_signal,
            "targets_met": self.targets_met(),
            "generated_at": datetime.now(UTC).isoformat(),
        }

    def targets_met(self) -> dict[str, bool]:
        return {
            "review_fatigue_minus_30": self.pr_review_fatigue_delta_pct <= -30.0,
            "nps_at_least_40": self.developer_nps >= 40.0,
            "fleet_at_least_10": self.fleet_repos_connected >= 10,
            "fp_within_10pct": self.false_positive_delta_vs_baseline_pct <= 10.0,
            "day_30_signal": self.day_30_governance_signal,
        }


def write_pilot_evidence(metrics: PilotMetrics, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics.to_dict(), indent=2), encoding="utf-8")
    return path
