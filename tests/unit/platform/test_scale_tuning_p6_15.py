"""P6-15 — scale production tuning from pilot feedback."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.scale_tuning import tune_from_pilot_feedback


def test_scale_tuning_high_load_recommendations() -> None:
    doc = Path("docs/operations/SCALE_PRODUCTION_TUNING.md")
    assert doc.is_file()

    report = tune_from_pilot_feedback(
        repo_count=750,
        scan_p95_ms=320_000,
        fleet_staleness_hours=3.0,
        compose_p95_ms=600,
    )
    assert report["status"] == "passed"
    assert report["recommendation_count"] >= 3
    areas = {item["area"] for item in report["recommendations"]}
    assert "store" in areas
    assert "scan" in areas

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-15-scale-tuning.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")


def test_scale_tuning_baseline_when_within_slo() -> None:
    report = tune_from_pilot_feedback(repo_count=50, scan_p95_ms=120_000)
    assert report["recommendations"][0]["priority"] == "low"
