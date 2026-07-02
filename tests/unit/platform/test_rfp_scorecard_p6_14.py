"""P6-14 — procurement RFP scorecard automation."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.rfp_scorecard import RFP_TARGET_PCT, compute_rfp_scorecard


def test_rfp_scorecard_meets_95_percent_target() -> None:
    scorecard = compute_rfp_scorecard(repo_root=Path("."))
    assert scorecard["passed"] is True
    assert scorecard["weighted_score_pct"] >= RFP_TARGET_PCT
    assert len(scorecard["categories"]) == 6
    assert "SonarQube" in scorecard["retired_stack_tools"]

    evidence = {
        "sprint": "P6-14",
        "target_pct": RFP_TARGET_PCT,
        "weighted_score_pct": scorecard["weighted_score_pct"],
        "passed": scorecard["passed"],
        "category_count": len(scorecard["categories"]),
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-rfp-scorecard.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
