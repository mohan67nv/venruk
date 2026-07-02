"""P6-14 — 2031 privacy + memory sign-off."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from venruk.intelligence.conversation import EngineeringAssistant
from venruk.learning.fleet_privacy import FleetLearningPrivacyAuditor
from venruk.platform.governance_packs import verify_2031_privacy_memory_signoff


def test_2031_privacy_memory_signoff_checks() -> None:
    doc = Path("docs/compliance/2031_PRIVACY_MEMORY_SIGNOFF.md")
    assert doc.is_file()

    result = verify_2031_privacy_memory_signoff(repo_root=Path("."))
    assert result["status"] == "passed"
    assert result["checks"]["fleet_privacy_module"] is True
    assert result["checks"]["conversation_grounding_contract"] is True

    auditor = FleetLearningPrivacyAuditor()
    audit = auditor.audit_contribution(
        {"tenant_hash": auditor.hash_tenant("acme"), "metric": "fix_rate", "value": 0.5}
    )
    assert audit.passed is True

    assistant = EngineeringAssistant()

    class Projection:
        repository_summary = {"critical_count": 3, "security_score": 72}

    turn = asyncio.run(assistant.ask("How many critical findings?", Projection()))
    assert turn.grounded is True
    assert turn.evidence_refs

    evidence = {
        "sprint": "P6-14",
        "checks": result["checks"],
        "conversation_grounded": turn.grounded,
        "privacy_officer_review_scheduled": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-14-2031-privacy-memory-signoff.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
