"""MRP-10 / P10-S2 — fleet scan job contract."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.job_contracts import FleetScanJob, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator


def test_submit_fleet_scan_aggregates_repo_results(tmp_path: Path) -> None:
    repo_a = tmp_path / "a"
    repo_b = tmp_path / "b"
    repo_a.mkdir()
    repo_b.mkdir()
    scan_a = MagicMock(scan_id="scan-a", findings=[1, 2])
    scan_b = MagicMock(scan_id="scan-b", findings=[3])

    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.side_effect = [
            MagicMock(scan=lambda **kw: scan_a),
            MagicMock(scan=lambda **kw: scan_b),
        ]
        orchestrator = JobOrchestrator()
        record = orchestrator.submit_fleet_scan(
            FleetScanJob(
                org_id="org-1",
                repo_roots=(str(repo_a), str(repo_b)),
                scan_mode="quick",
            )
        )

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["completed"] == 2
    assert record.result["failed"] == 0
    poll = orchestrator.poll(record.job_id)
    assert poll is not None
    assert poll.completed == 2
    assert len(poll.repo_results) == 2


def test_api_fleet_scan_endpoint_returns_202(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    repo = tmp_path / "repo"
    repo.mkdir()
    scan = MagicMock(scan_id="scan-api", findings=[])

    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.return_value.scan.return_value = scan
        from fastapi.testclient import TestClient
        from venruk.api.server import create_api_app

        client = TestClient(create_api_app())
        response = client.post(
            "/jobs/fleet-scan",
            json={
                "org_id": "org-test",
                "repo_roots": [str(repo)],
                "scan_mode": "quick",
            },
            headers={"X-Venruk-Subject": "dev", "X-Venruk-Roles": "admin"},
        )

    assert response.status_code == 202
    assert response.json()["job_type"] == "fleet.scan"
    assert "job_id" in response.json()
