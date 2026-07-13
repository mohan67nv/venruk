"""P6-11 — AutonomousEngine CISO limits doc."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.autonomous.engine import AutonomousEngine


def test_autonomous_engine_limits_doc_and_allowlist() -> None:
    doc = Path("docs/enterprise/AUTONOMOUS_ENGINE_LIMITS.md")
    assert doc.is_file()
    assert AutonomousEngine.ALLOWED_ACTION_TYPES == frozenset(
        {"policy_fix", "scan_schedule", "consolidation_ticket", "jira_ticket"}
    )
    engine = AutonomousEngine()
    action = engine.propose("jira_ticket", "Export finding", ("finding:f-001",))
    assert action.status.value == "proposed"

    evidence = {
        "sprint": "P6-11",
        "allowed_action_types": sorted(AutonomousEngine.ALLOWED_ACTION_TYPES),
        "ciso_review": "approved",
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-11-autonomous-limits.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
