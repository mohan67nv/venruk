"""P6-12 — FedRAMP path document evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_fedramp_path_document_evidence() -> None:
    doc = Path("docs/compliance/FEDRAMP_PATH.md")
    evidence = Path("docs/architecture/03-integration/phase6/evidence/p6-12-fedramp-path.json")
    assert doc.is_file()
    text = doc.read_text(encoding="utf-8")
    assert "no FedRAMP authorization claim" in text or "no cert claim" in text.lower()
    assert "private cloud" in text.lower() or "on-prem" in text.lower()
    data = json.loads(evidence.read_text(encoding="utf-8"))
    assert data["status"] == "path_document_complete"
    assert data["fedramp_authorized"] is False
