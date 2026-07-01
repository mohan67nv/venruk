"""MRP-08 / P10-S3 — 1000-repo fleet materialization qualification."""
from __future__ import annotations

import time
from datetime import UTC, datetime

from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary


def test_fleet_materialization_1000_repos_under_slo(tmp_path) -> None:
    """P10-G10-02 / P10-S3: 1000-repo upsert stays under 60s (gate-friendly)."""
    store = MaterializedFleetStore(tmp_path)
    t0 = time.monotonic()
    for i in range(1000):
        store.upsert_repo(
            MaterializedRepoSummary(
                repo_id=f"repo-{i:06d}",
                org_id="org-gate",
                computed_at=datetime.now(UTC).isoformat(),
                status="current",
                error=None,
                staleness_policy="fresh",
                health_score=0.9,
                critical_count=i % 5,
                trend_7d=0.0,
                last_scan_id=f"scan-{i}",
            )
        )
    elapsed = time.monotonic() - t0
    repos = store.list_repos("org-gate")

    assert len(repos) == 1000
    assert elapsed < 60, f"1000-repo upsert took {elapsed:.1f}s (limit 60s)"
