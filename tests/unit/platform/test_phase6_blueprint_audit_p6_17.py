"""P6-17 — reject-first blueprint audit gate."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.phase6_blueprint_audit import audit_phase6_blueprint


def test_phase6_blueprint_audit_zero_omissions() -> None:
    report = audit_phase6_blueprint(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["omission_count"] == 0
    assert report["requirements_checked"] >= 20

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-17-blueprint-audit.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
