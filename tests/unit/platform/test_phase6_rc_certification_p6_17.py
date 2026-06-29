"""P6-17 — Phase 6 RC architecture certification."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.phase6_rc_certification import (
    build_phase6_rc_certification,
    verify_scale_signoff,
)


def test_principal_architect_scale_signoff() -> None:
    report = verify_scale_signoff(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["repo_count"] >= 2000

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-17-scale-signoff.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")


def test_phase6_rc_architecture_certification_pass() -> None:
    cert_doc = Path("docs/architecture/03-integration/phase6/PHASE6_RC_ARCHITECTURE_CERTIFICATION.md")
    assert cert_doc.is_file()

    report = build_phase6_rc_certification(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["certification"] == "PASS"
    assert report["overall_score"] == 100
    assert report["blueprint_audit"]["omission_count"] == 0
    assert report["gap_matrix"]["completion_pct"] >= 95.0

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-17-rc-certification.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
