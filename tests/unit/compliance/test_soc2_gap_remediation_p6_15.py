"""P6-15 — SOC2 observation gap remediation."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.soc2_gap_remediation import build_soc2_gap_remediation_report


def test_soc2_gap_remediation_report() -> None:
    doc = Path("docs/compliance/SOC2_OBSERVATION_GAP_REMEDIATION.md")
    assert doc.is_file()

    report = build_soc2_gap_remediation_report(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["gap_count"] >= 5
    assert report["remediated_count"] >= 3

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-15-soc2-gap-remediation.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
