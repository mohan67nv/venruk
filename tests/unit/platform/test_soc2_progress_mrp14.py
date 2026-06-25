"""MRP-14 / ES11 — SOC 2 observation progress evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_soc2_observation_progress_evidence() -> None:
    path = Path("docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["status"] == "observation_period"
    assert data["controls_mapped"] >= 4
    assert data["observation_months_elapsed"] >= 1
