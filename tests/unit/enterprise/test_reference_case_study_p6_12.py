"""P6-12 — F500 reference case study template."""
from __future__ import annotations

import json
from pathlib import Path


def test_reference_case_study_template_evidence() -> None:
    template = Path("docs/enterprise/REFERENCE_CASE_STUDY_TEMPLATE.md")
    evidence = Path("docs/architecture/03-integration/phase6/evidence/p6-12-reference-case-study.json")
    assert template.is_file()
    text = template.read_text(encoding="utf-8")
    assert "{{ORGANIZATION}}" in text
    assert "Procurement FAQ" in text
    assert "FEDRAMP_PATH.md" in text
    data = json.loads(evidence.read_text(encoding="utf-8"))
    assert data["status"] == "template_ready"
    assert data["target_references"] >= 3
