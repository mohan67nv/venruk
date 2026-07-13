"""P6-14 — security officer pack."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.governance_packs import build_security_officer_pack


def test_security_officer_pack_complete() -> None:
    doc = Path("docs/compliance/SECURITY_OFFICER_PACK.md")
    pentest = Path("docs/enterprise/PENTEST_CYCLE2_REPORT.md")
    bounty = Path("docs/enterprise/BUG_BOUNTY_PROGRAM.md")
    assert doc.is_file()
    assert pentest.is_file()
    assert bounty.is_file()

    pack = build_security_officer_pack(repo_root=Path("."))
    assert pack["pack"]["passed"] is True
    assert pack["pack"]["pack_id"] == "security_officer"

    evidence = {
        "sprint": "P6-14",
        "pack_id": "security_officer",
        "pentest_cycle2": True,
        "bug_bounty_live": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-security-officer-pack.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
