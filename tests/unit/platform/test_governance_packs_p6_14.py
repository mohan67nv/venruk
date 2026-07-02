"""P6-14 — governance pack assembly."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.governance_packs import (
    build_audit_officer_pack,
    build_privacy_officer_pack,
    build_security_officer_pack,
    verify_2031_privacy_memory_signoff,
)
from venruk.platform.rfp_scorecard import compute_rfp_scorecard


def test_all_governance_packs_and_rfp_scorecard() -> None:
    privacy = build_privacy_officer_pack(repo_root=Path("."))
    audit = build_audit_officer_pack(repo_root=Path("."))
    security = build_security_officer_pack(repo_root=Path("."))
    signoff = verify_2031_privacy_memory_signoff(repo_root=Path("."))
    rfp = compute_rfp_scorecard(repo_root=Path("."))

    assert privacy["pack"]["passed"] is True
    assert audit["pack"]["passed"] is True
    assert security["pack"]["passed"] is True
    assert signoff["status"] == "passed"
    assert rfp["passed"] is True

    evidence = {
        "sprint": "P6-14",
        "privacy_officer_pack": privacy["pack"]["passed"],
        "audit_officer_pack": audit["pack"]["passed"],
        "security_officer_pack": security["pack"]["passed"],
        "2031_privacy_memory_signoff": signoff["status"] == "passed",
        "rfp_scorecard_pct": rfp["weighted_score_pct"],
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-governance-packs.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
