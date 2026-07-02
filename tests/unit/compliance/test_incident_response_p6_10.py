"""P6-10 — incident response and tabletop evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_incident_response_artifacts_exist() -> None:
    runbook = Path("docs/operations/INCIDENT_RESPONSE_RUNBOOK.md")
    tabletop = Path("docs/platform_qualification/PQP-6/evidence/incident-tabletop-p6-10.json")
    assert runbook.is_file()
    data = json.loads(tabletop.read_text(encoding="utf-8"))
    assert data["status"] == "tabletop_complete"
    assert data["scenarios_exercised"] >= 2
    assert "sso_outage" in data["scenarios"]
