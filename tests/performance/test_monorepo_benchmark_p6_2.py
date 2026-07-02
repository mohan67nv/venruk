"""P6-2 — monorepo scan benchmark gate (<5 min full scan target)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode

FIXTURE_ROOT = (
    Path(__file__).resolve().parents[2]
    / "docs/platform_qualification/fixtures/large-python-app"
)
EVIDENCE_PATH = Path("docs/architecture/03-integration/phase6/evidence/p6-2-monorepo-benchmark.json")
FULL_SCAN_BUDGET_SEC = 300.0
INCREMENTAL_BUDGET_SEC = 120.0


def test_monorepo_full_scan_under_p6_budget() -> None:
    assert FIXTURE_ROOT.is_dir(), f"missing fixture {FIXTURE_ROOT}"
    t0 = time.monotonic()
    result = ScanService(root_path=FIXTURE_ROOT).scan(scan_mode=ScanMode.QUICK, persist=False)
    elapsed = time.monotonic() - t0

    report = {
        "schema": "monorepo-benchmark/1.0",
        "sprint": "P6-2",
        "fixture": str(FIXTURE_ROOT),
        "full_scan_seconds": round(elapsed, 2),
        "full_scan_budget_seconds": FULL_SCAN_BUDGET_SEC,
        "incremental_budget_seconds": INCREMENTAL_BUDGET_SEC,
        "finding_count": len(result.findings),
        "parallel_workers": result.metadata.get("incremental", {}).get("parallel_workers"),
        "gate_pass": elapsed <= FULL_SCAN_BUDGET_SEC,
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    assert len(result.findings) >= 1
    assert elapsed <= FULL_SCAN_BUDGET_SEC, f"full scan {elapsed:.1f}s exceeds {FULL_SCAN_BUDGET_SEC}s"


def test_scan_incremental_metadata_present(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n", encoding="utf-8")
    result = ScanService(root_path=root).scan_incremental(persist=False)
    inc = result.metadata.get("incremental", {})
    assert inc.get("mode") == ScanMode.CHANGED.value
    assert "parallel_workers" in inc
