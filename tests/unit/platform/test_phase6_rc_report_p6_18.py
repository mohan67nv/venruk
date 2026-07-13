"""P6-18 — formal RC certification report + PQP release v3."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.procurement_signoff import (
    build_phase6_rc_certification_report,
    build_pqp_release_v3_update,
)


def test_phase6_rc_certification_report_pass() -> None:
    cert_doc = Path("docs/architecture/03-integration/phase6/PHASE6_RC_CERTIFICATION_REPORT.md")
    signoff_doc = Path("docs/architecture/03-integration/phase6/PHASE6_PROCUREMENT_SIGNOFF.md")
    assert cert_doc.is_file()
    assert signoff_doc.is_file()

    report = build_phase6_rc_certification_report(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["formal_verdict"] == "PASS"
    assert report["procurement_score"] >= 95.0

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-18-rc-certification-report.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")


def test_pqp_release_v3_procurement_complete() -> None:
    pqp_doc = Path("docs/platform_qualification/PQP_RELEASE_CERTIFICATION.md")
    assert pqp_doc.is_file()
    content = pqp_doc.read_text(encoding="utf-8")
    assert "v3" in content
    assert "97.92" in content or "procurement-complete" in content.lower()

    update = build_pqp_release_v3_update(repo_root=Path("."))
    assert update["status"] == "passed"
    assert update["decision"] == "PASS"
    assert update["procurement_score"] >= 95.0

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-18-pqp-release-v3.json")
    out.write_text(json.dumps(update, indent=2), encoding="utf-8")
