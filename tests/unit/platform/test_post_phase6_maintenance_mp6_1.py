"""MP6-1 — frozen Phase 6 baseline maintenance gate."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.post_phase6_maintenance import verify_frozen_baseline


def test_frozen_baseline_maintenance_gate() -> None:
    report = verify_frozen_baseline(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["blueprint_omission_count"] == 0
    assert report["procurement_score"] >= 95.0
    assert report["checks"]["maintenance_gates_in_ci"] is True

    out = Path("docs/architecture/03-integration/post_phase6/evidence/mp6-1-frozen-baseline.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
