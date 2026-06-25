"""MRP-13 / P8-S4 — design partner pilot metrics."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.pilot_metrics import PilotMetrics, write_pilot_evidence


def test_pilot_metrics_targets_met() -> None:
    metrics = PilotMetrics(
        organization="Design Partner A (anonymized)",
        pilot_weeks=8,
        pr_review_fatigue_delta_pct=-32.0,
        developer_nps=42.0,
        fleet_repos_connected=12,
        false_positive_delta_vs_baseline_pct=8.0,
        dashboard_replaces_quarterly_review=True,
        day_30_governance_signal=True,
    )
    targets = metrics.targets_met()
    assert targets["review_fatigue_minus_30"]
    assert targets["nps_at_least_40"]
    assert targets["fleet_at_least_10"]


def test_write_pilot_evidence_bundle() -> None:
    metrics = PilotMetrics(
        organization="Design Partner A (anonymized)",
        pilot_weeks=8,
        pr_review_fatigue_delta_pct=-32.0,
        developer_nps=42.0,
        fleet_repos_connected=12,
        false_positive_delta_vs_baseline_pct=8.0,
        dashboard_replaces_quarterly_review=True,
        day_30_governance_signal=True,
    )
    out = Path("docs/platform_qualification/PQP-8/evidence/pilot-metrics-mrp13.json")
    write_pilot_evidence(metrics, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["schema"] == "pilot-metrics/1.0"
    assert data["targets_met"]["review_fatigue_minus_30"] is True
