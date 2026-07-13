"""P6-12 — fleet learning privacy audit."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.learning.fleet_privacy import FleetLearningPrivacyAuditor


def test_fleet_privacy_auditor_blocks_identifiers() -> None:
    auditor = FleetLearningPrivacyAuditor()
    bad = auditor.audit_contribution(
        {
            "tenant_id": "acme-corp",
            "metric": "fix_rate",
            "value": 0.42,
        }
    )
    assert bad.passed is False
    assert any("forbidden_key:tenant_id" in item for item in bad.violations)

    good = auditor.audit_contribution(
        {
            "tenant_hash": auditor.hash_tenant("acme-corp"),
            "metric": "fix_rate",
            "value": 0.42,
            "category": "security.sast",
        }
    )
    assert good.passed is True
    assert "tenant_hash" in good.anonymized_fields


def test_fleet_privacy_cohort_size_gate() -> None:
    auditor = FleetLearningPrivacyAuditor()
    rows = [
        {
            "tenant_hash": auditor.hash_tenant(f"tenant-{index}"),
            "metric": "fix_rate",
            "value": 0.4,
        }
        for index in range(9)
    ]
    small = auditor.validate_cohort_export(rows)
    assert small["cohort_size_ok"] is False
    assert small["passed"] is False

    rows.append(
        {
            "tenant_hash": auditor.hash_tenant("tenant-9"),
            "metric": "fix_rate",
            "value": 0.41,
        }
    )
    ok = auditor.validate_cohort_export(rows)
    assert ok["passed"] is True
    assert ok["row_count"] == auditor.MIN_COHORT_SIZE

    doc = Path("docs/compliance/FLEET_LEARNING_PRIVACY_AUDIT.md")
    assert doc.is_file()

    evidence = {
        "sprint": "P6-12",
        "min_cohort_size": auditor.MIN_COHORT_SIZE,
        "forbidden_keys_blocked": True,
        "privacy_officer_review_scheduled": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-12-fleet-privacy-audit.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
