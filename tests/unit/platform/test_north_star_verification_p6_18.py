"""P6-18 — north-star retired stack verification."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.procurement_signoff import verify_north_star_retirement
from venruk.platform.rfp_scorecard import RETIRED_STACK_TOOLS


def test_north_star_all_fragments_retirable() -> None:
    report = verify_north_star_retirement(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["buyer_can_retire_stack"] is True
    assert report["fragments_verified"] == len(RETIRED_STACK_TOOLS)

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-18-north-star-verification.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
