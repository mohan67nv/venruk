"""P6-10 — change management GitHub Actions evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_change_management_workflow_and_docs() -> None:
    workflow = Path(".github/workflows/production-release.yml")
    doc = Path("docs/operations/CHANGE_MANAGEMENT.md")
    evidence = Path("docs/architecture/03-integration/phase6/evidence/p6-10-change-management.json")
    assert workflow.is_file()
    assert doc.is_file()
    workflow_text = workflow.read_text(encoding="utf-8")
    assert "environment: production" in workflow_text
    assert "workflow_dispatch" in workflow_text
    data = json.loads(evidence.read_text(encoding="utf-8"))
    assert data["workflow"] == "production-release.yml"
    assert data["requires_environment_approval"] is True
