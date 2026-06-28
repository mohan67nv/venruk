"""P6-14 — audit officer pack."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.governance_packs import build_audit_officer_pack


def test_audit_officer_pack_observation_active() -> None:
    doc = Path("docs/compliance/AUDIT_OFFICER_PACK.md")
    soc2 = Path("docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json")
    assert doc.is_file()
    assert soc2.is_file()

    pack = build_audit_officer_pack(repo_root=Path("."))
    assert pack["pack"]["passed"] is True
    assert pack["observation_period_active"] is True
    assert pack["type_ii_report_issued"] is False
    text = doc.read_text(encoding="utf-8")
    assert "Type II report pending" in text or "not yet issued" in text.lower()

    evidence = {
        "sprint": "P6-14",
        "pack_id": "audit_officer",
        "observation_period_active": pack["observation_period_active"],
        "type_ii_report_issued": pack["type_ii_report_issued"],
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-audit-officer-pack.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
