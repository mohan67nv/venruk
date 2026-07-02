"""P6-6 — GDPR bulk erasure benchmark (10k scan purge gate)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from venruk.store import FilesystemStore
from venruk.trust.gdpr_scale import seed_benchmark_scans
from venruk.trust.purge import purge_scans_bulk

SCAN_COUNT = 10_000
PURGE_BUDGET_SEC = 120.0
EVIDENCE_PATH = Path("docs/architecture/03-integration/phase6/evidence/p6-6-gdpr-erasure-benchmark.json")


def test_gdpr_bulk_purge_10k_scans_under_budget(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    store = FilesystemStore.init(root)
    seed_benchmark_scans(store, SCAN_COUNT)
    assert len(store.list_scans()) == SCAN_COUNT

    t0 = time.monotonic()
    result = purge_scans_bulk(
        store,
        actor="privacy-officer",
        tenant_id="tenant-gdpr",
        project_root=root,
    )
    elapsed = time.monotonic() - t0

    assert result["requested"] == SCAN_COUNT
    assert result["deleted"] == SCAN_COUNT
    assert len(store.list_scans()) == 0
    assert elapsed <= PURGE_BUDGET_SEC, f"10k purge took {elapsed:.1f}s (budget {PURGE_BUDGET_SEC}s)"

    evidence = {
        "generated_at": "2026-07-01T00:00:00+00:00",
        "sprint": "P6-6",
        "scan_count": SCAN_COUNT,
        "purge_budget_seconds": PURGE_BUDGET_SEC,
        "wall_time_seconds": round(elapsed, 3),
        "purge_engine_seconds": result["wall_time_seconds"],
        "deleted": result["deleted"],
        "status": "passed",
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
