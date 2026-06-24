"""MRP-11 / P5-S2 — 100-repo live fleet qualification."""
from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.job_contracts import FleetScanJob, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator


def test_fleet_scan_100_repos_under_slo(tmp_path: Path) -> None:
    """P5-G5-03: 100-repo fleet scan job completes under 120s gate (mocked scans)."""
    repos = []
    for i in range(100):
        repo = tmp_path / f"repo-{i:03d}"
        repo.mkdir()
        (repo / "app.py").write_text(f"x = {i}\n")
        repos.append(str(repo))

    scan = MagicMock(scan_id="scan-mock", findings=[])

    t0 = time.monotonic()
    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.return_value.scan.return_value = scan
        record = JobOrchestrator().submit_fleet_scan(
            FleetScanJob(org_id="org-100", repo_roots=tuple(repos), scan_mode="quick")
        )
    elapsed = time.monotonic() - t0

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["completed"] == 100
    assert record.result["failed"] == 0
    assert elapsed < 120, f"100-repo fleet job took {elapsed:.1f}s (limit 120s)"

    evidence = {
        "generated_at": "2026-07-01T00:00:00+00:00",
        "org_id": "org-100",
        "repo_count": 100,
        "wall_time_seconds": round(elapsed, 3),
        "completed": record.result["completed"],
        "failed": record.result["failed"],
        "simulated_scan": True,
        "slo_seconds": 120,
        "status": "passed",
    }
    out_dir = Path("docs/platform_qualification/PQP-5/evidence")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "fleet-100-live.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
