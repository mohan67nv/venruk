"""P6-12 — Enterprise 24/7 support runbook evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_support_24x7_runbook_evidence() -> None:
    runbook = Path("docs/operations/SUPPORT_24X7_RUNBOOK.md")
    evidence = Path("docs/architecture/03-integration/phase6/evidence/p6-12-support-24x7.json")
    assert runbook.is_file()
    text = runbook.read_text(encoding="utf-8")
    assert "SEV-1" in text
    assert "Enterprise" in text
    data = json.loads(evidence.read_text(encoding="utf-8"))
    assert data["status"] == "runbook_complete"
    assert data["coverage"] == "24x7"
    assert data["sev1_first_response_minutes"] == 15
