"""P6-16 — VDS rollout audit across 2031 modes."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.vds_rollout_audit import MODES_2031, audit_vds_rollout


def test_vds_rollout_audit_passes() -> None:
    report = audit_vds_rollout(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["mode_count"] == len(MODES_2031)
    assert all(report["components"].values())

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-16-vds-rollout-audit.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
