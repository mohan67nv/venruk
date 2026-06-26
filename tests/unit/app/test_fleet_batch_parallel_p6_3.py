"""P6-3 — parallel fleet batch mode and 500-repo load gate."""
from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.job_contracts import FleetAnalyzeJob, FleetScanJob, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator
from venruk.platform.fleet_load_report import build_fleet_load_report


def _make_repos(tmp_path: Path, count: int) -> tuple[str, ...]:
    repos: list[str] = []
    for i in range(count):
        repo = tmp_path / f"repo-{i:04d}"
        repo.mkdir()
        (repo / "app.py").write_text(f"x = {i}\n")
        repos.append(str(repo))
    return tuple(repos)


def test_fleet_scan_uses_parallel_batch_mode(tmp_path: Path) -> None:
    repos = _make_repos(tmp_path, 8)
    scan = MagicMock(scan_id="scan-mock", findings=[])

    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.return_value.scan.return_value = scan
        record = JobOrchestrator().submit_fleet_scan(
            FleetScanJob(
                org_id="org-parallel",
                repo_roots=repos,
                scan_mode="quick",
                parallel_workers=4,
            )
        )

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["batch_mode"] == "parallel"
    assert record.result["parallel_workers"] == 4
    assert record.result["completed"] == 8


def test_fleet_analyze_500_repos_under_budget(tmp_path: Path) -> None:
    """P6-3: 500-repo fleet analyze completes under 60s (mocked analyze)."""
    repos = _make_repos(tmp_path, 500)
    analyze_result = MagicMock(
        scan_id="scan-analyze",
        errors=[],
        ok=True,
    )

    t0 = time.monotonic()
    with patch(
        "venruk.app.runtime_orchestrator.IntelligenceRuntimeOrchestrator.analyze_incremental",
        return_value=analyze_result,
    ):
        record = JobOrchestrator().submit_fleet_analyze(
            FleetAnalyzeJob(
                org_id="org-500",
                repo_roots=repos,
                parallel_workers=8,
            )
        )
    elapsed = time.monotonic() - t0

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["completed"] == 500
    assert record.result["failed"] == 0
    assert record.result["batch_mode"] == "parallel"
    assert elapsed < 60, f"500-repo fleet analyze took {elapsed:.1f}s (budget 60s)"

    evidence = build_fleet_load_report(
        job_type="fleet.analyze",
        repo_count=500,
        wall_time_seconds=elapsed,
        completed=record.result["completed"],
        failed=record.result["failed"],
        batch_mode=record.result["batch_mode"],
        parallel_workers=record.result["parallel_workers"],
    )
    out_dir = Path("docs/architecture/03-integration/phase6/evidence")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "p6-3-fleet-load-report.json").write_text(
        json.dumps(evidence, indent=2),
        encoding="utf-8",
    )
    assert evidence["status"] == "passed"
