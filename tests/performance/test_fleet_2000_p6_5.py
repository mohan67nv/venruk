"""P6-5 — 2000-repo synthetic fleet proof (sub-5min gate, mocked scans)."""
from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.job_contracts import FleetScanJob, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator

FLEET_2000_BUDGET_SEC = 300.0
EVIDENCE_PATH = Path("docs/architecture/03-integration/phase6/evidence/p6-5-fleet-2000-proof.json")


def _make_repos(tmp_path: Path, count: int) -> tuple[str, ...]:
    repos: list[str] = []
    for i in range(count):
        repo = tmp_path / f"repo-{i:05d}"
        repo.mkdir()
        (repo / "app.py").write_text(f"x = {i}\n")
        repos.append(str(repo))
    return tuple(repos)


def test_fleet_scan_2000_repos_under_five_minutes(tmp_path: Path) -> None:
    repos = _make_repos(tmp_path, 2000)
    scan = MagicMock(scan_id="scan-2000", findings=[])

    t0 = time.monotonic()
    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.return_value.scan.return_value = scan
        record = JobOrchestrator().submit_fleet_scan(
            FleetScanJob(
                org_id="org-2000",
                tenant_id="tenant-procurement",
                repo_roots=repos,
                scan_mode="quick",
                parallel_workers=8,
            )
        )
    elapsed = time.monotonic() - t0

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["completed"] == 2000
    assert record.result["failed"] == 0
    assert record.result["batch_mode"] == "parallel"
    assert elapsed <= FLEET_2000_BUDGET_SEC, f"2000-repo fleet took {elapsed:.1f}s (budget {FLEET_2000_BUDGET_SEC}s)"

    evidence = {
        "generated_at": "2026-07-01T00:00:00+00:00",
        "sprint": "P6-5",
        "org_id": "org-2000",
        "tenant_id": "tenant-procurement",
        "repo_count": 2000,
        "wall_time_seconds": round(elapsed, 3),
        "batch_mode": record.result["batch_mode"],
        "parallel_workers": record.result["parallel_workers"],
        "slo_seconds": FLEET_2000_BUDGET_SEC,
        "simulated_scan": True,
        "status": "passed",
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
