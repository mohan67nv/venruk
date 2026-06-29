"""P6-17 — BUILD_STATUS_GAP_MATRIX code-item completion gate."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.phase6_gap_matrix import GAP_MATRIX_TARGET_PCT, compute_phase6_gap_matrix


def test_phase6_gap_matrix_meets_target() -> None:
    report = compute_phase6_gap_matrix(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["completion_pct"] >= GAP_MATRIX_TARGET_PCT
    assert report["code_items_complete"] == report["code_items_total"]

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-17-gap-matrix.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
