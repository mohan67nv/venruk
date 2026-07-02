"""P6-9 — ISO 27001 gap assessment evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_iso27001_gap_assessment_evidence() -> None:
    path = Path("docs/platform_qualification/PQP-6/evidence/iso27001-gap-p6-9.json")
    doc = Path("docs/compliance/ISO27001_GAP_ASSESSMENT.md")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert doc.is_file()
    assert data["status"] == "gap_assessment_complete"
    assert data["soc2_overlap_pct"] >= 70
    assert data["controls_mapped"] >= 4
    assert data["gaps_identified"] >= 1
