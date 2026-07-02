"""P6-18 — procurement complete sign-off gate."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.procurement_signoff import (
    PROCUREMENT_SCORE_MAX,
    PROCUREMENT_SCORE_MIN,
    build_procurement_signoff_report,
    compute_procurement_score,
)


def test_procurement_signoff_score_in_target_range() -> None:
    score = compute_procurement_score(repo_root=Path("."))
    report = build_procurement_signoff_report(repo_root=Path("."))

    assert PROCUREMENT_SCORE_MIN <= score <= PROCUREMENT_SCORE_MAX
    assert report["status"] == "passed"
    assert report["certification"] == "PASS"
    assert report["rfp_score_pct"] >= 95.0

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-18-procurement-signoff.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
