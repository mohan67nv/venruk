"""P6-18 — final governance gate (Privacy, Audit, CISO, Procurement)."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.procurement_signoff import build_final_governance_gate


def test_final_governance_gate_all_officers_pass() -> None:
    report = build_final_governance_gate(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["all_officers_pass"] is True
    for officer_id in ("privacy_officer", "audit_officer", "ciso", "procurement"):
        assert report["officers"][officer_id]["passed"] is True

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-18-final-governance-gate.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
