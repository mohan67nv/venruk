"""P6-17 — FINAL_VENRUK_2031 production criteria verification."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.phase6_2031_production_verifier import verify_2031_production_criteria


def test_2031_production_criteria_verified() -> None:
    report = verify_2031_production_criteria(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["criteria_verified"] == report["criteria_total"]

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-17-2031-production.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
