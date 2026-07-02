"""P6-11 — bug bounty launch evidence."""
from __future__ import annotations

import json
from pathlib import Path


def test_bug_bounty_program_live() -> None:
    doc = Path("docs/enterprise/BUG_BOUNTY_PROGRAM.md")
    evidence = Path("docs/platform_qualification/PQP-7/evidence/bug-bounty-launch-p6-11.json")
    assert doc.is_file()
    data = json.loads(evidence.read_text(encoding="utf-8"))
    assert data["status"] == "live"
    assert data["open_critical_prerequisite_met"] is True
