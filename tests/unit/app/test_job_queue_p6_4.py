"""P6-4 — worker queue + tenant isolation + snapshot scheduling."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.app.job_contracts import (
    FleetScanJob,
    JobStatus,
    LearningSnapshotJob,
)
from venruk.app.job_orchestrator import JobOrchestrator, reset_job_orchestrator
from venruk.platform.queue_backend import InMemoryQueueBackend
from venruk.saas.control_plane import SaaSControlPlane


@pytest.fixture(autouse=True)
def _reset_orchestrator() -> None:
    reset_job_orchestrator(queue=InMemoryQueueBackend(), worker_mode="inline")
    yield
    reset_job_orchestrator()


def test_consumer_mode_returns_queued_before_worker() -> None:
    reset_job_orchestrator(queue=InMemoryQueueBackend(), worker_mode="consumer")
    from venruk.app.job_orchestrator import get_job_orchestrator

    scan = MagicMock(scan_id="scan-q", findings=[])
    orchestrator = get_job_orchestrator()

    with patch("venruk.app.scan_service.ScanService") as svc_cls:
        svc_cls.return_value.scan.return_value = scan
        record = orchestrator.submit_fleet_scan(
            FleetScanJob(org_id="org-q", tenant_id="tenant-a", repo_roots=("/tmp/a",))
        )

    assert record.status == JobStatus.QUEUED
    finished = orchestrator.run_worker_once(timeout=0.1)
    assert finished is not None
    assert finished.status == JobStatus.SUCCEEDED


def test_cross_tenant_get_denied() -> None:
    orchestrator = JobOrchestrator(worker_mode="inline")
    with patch("venruk.app.workspace_service.WorkspaceService") as ws_cls:
        ws_cls.return_value.build.return_value = MagicMock(workspace_id="ws-1")
        record = orchestrator.submit_workspace_build("/tmp", tenant_id="tenant-a")

    assert orchestrator.get(record.job_id, tenant_id="tenant-a") is not None
    with pytest.raises(PermissionError):
        orchestrator.get(record.job_id, tenant_id="tenant-b")


def test_learning_snapshot_enqueued_via_control_plane(tmp_path: Path) -> None:
    registry = tmp_path / ".venruk" / "fleet" / "registry.json"
    registry.parent.mkdir(parents=True)
    registry.write_text('{"schema_version":"fleet_registry.v1","repos":[]}', encoding="utf-8")

    plane = SaaSControlPlane()
    plane.provision("tenant-snap", "Tenant Snap", region="us-east-1")

    with patch("venruk.learning.fabric.LearningFabric.snapshot_now", return_value="snap-ref-1"):
        with patch("venruk.fleet.persistence.load_fleet_registry") as load_reg:
            load_reg.return_value = MagicMock()
            result = plane.schedule_learning_snapshot(
                "tenant-snap",
                organization_id="org-1",
                project_root=str(tmp_path),
                fleet_registry_path=str(registry),
            )

    assert result["job_type"] == "learning.snapshot"
    assert result["job_id"].startswith("job-")
    assert result["status"] in {JobStatus.SUCCEEDED.value, JobStatus.QUEUED.value}


def test_fleet_scheduler_hourly_enqueues(tmp_path: Path) -> None:
    from venruk.fleet.scheduler import FleetSnapshotScheduler

    with patch("venruk.app.job_executor.JobExecutor.execute_fleet_snapshot") as execute:
        execute.return_value = {"snapshot_ref": "snap-hourly", "tenant_id": "tenant-h"}
        result = FleetSnapshotScheduler().schedule_hourly(
            "tenant-h",
            "org-h",
            tmp_path,
        )

    assert result["cron"] == "0 * * * *"
    assert result["job_id"].startswith("job-")
    assert result["job_type"] == "fleet.snapshot"


def test_worker_queue_evidence_report() -> None:
    from venruk.platform.job_queue_report import build_worker_queue_report

    evidence = build_worker_queue_report(
        queue_backend="memory",
        worker_mode="consumer",
        tenant_isolation=True,
        job_types=("fleet.scan", "fleet.analyze", "learning.snapshot", "fleet.snapshot"),
    )
    out_dir = Path("docs/architecture/03-integration/phase6/evidence")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "p6-4-worker-queue-report.json").write_text(
        json.dumps(evidence, indent=2),
        encoding="utf-8",
    )
    assert evidence["status"] == "passed"
