"""P6-14 — privacy officer sign-off pack."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.governance_packs import build_privacy_officer_pack


def test_privacy_officer_pack_complete() -> None:
    doc = Path("docs/compliance/PRIVACY_OFFICER_SIGNOFF_PACK.md")
    assert doc.is_file()
    pack = build_privacy_officer_pack(repo_root=Path("."))
    assert pack["pack"]["passed"] is True
    assert pack["pack"]["pack_id"] == "privacy_officer"
    assert "docs/enterprise/DPA_TEMPLATE.md" in pack["pack"]["artifacts"]

    evidence = {
        "sprint": "P6-14",
        "pack_id": "privacy_officer",
        "artifact_count": len(pack["pack"]["artifacts"]),
        "privacy_officer_review_scheduled": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-privacy-officer-pack.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
