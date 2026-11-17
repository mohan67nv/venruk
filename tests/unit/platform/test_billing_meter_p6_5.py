"""P6-5 — metered job billing hooks."""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from venruk.app.job_contracts import FleetScanJob, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator, reset_job_orchestrator
from venruk.platform.billing import (
    JsonlBillingMeter,
    MeteredJobEvent,
    StripeBillingAdapter,
    meter_from_job_result,
)
from venruk.platform.queue_backend import InMemoryQueueBackend


def test_meter_from_fleet_job_result() -> None:
    event = meter_from_job_result(
        tenant_id="tenant-b",
        job_type="fleet.scan",
        job_id="job-1",
        status="succeeded",
        result={"org_id": "org-1", "completed": 50, "repo_results": [{"status": "succeeded"}] * 50},
    )
    assert event.repo_count == 50
    assert event.organization_id == "org-1"


def test_jsonl_billing_meter_writes_event(tmp_path) -> None:
    path = tmp_path / "billing.jsonl"
    meter = JsonlBillingMeter(path)
    payload = meter.record_job(
        MeteredJobEvent(
            tenant_id="tenant-b",
            job_type="fleet.analyze",
            job_id="job-2",
            status="succeeded",
            repo_count=10,
        )
    )
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["job_id"] == payload["job_id"]


def test_stripe_adapter_defers_without_secret_key(tmp_path) -> None:
    meter = StripeBillingAdapter(stripe_secret_key=None, fallback=JsonlBillingMeter(tmp_path / "b.jsonl"))
    payload = meter.record_job(
        MeteredJobEvent("tenant-b", "learning.snapshot", "job-3", "succeeded")
    )
    assert payload["stripe_sync"] == "deferred_local"


def test_orchestrator_records_billing_on_fleet_scan(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_BILLING_TIER", "pro")
    reset_job_orchestrator(queue=InMemoryQueueBackend(), worker_mode="inline")
    repo = tmp_path / "repo"
    repo.mkdir()
    scan = MagicMock(scan_id="scan-bill", findings=[])

    with patch("venruk.platform.billing.resolve_billing_meter") as resolve_meter:
        meter = MagicMock()
        resolve_meter.return_value = meter
        with patch("venruk.app.scan_service.ScanService") as svc_cls:
            svc_cls.return_value.scan.return_value = scan
            record = JobOrchestrator().submit_fleet_scan(
                FleetScanJob(
                    org_id="org-bill",
                    tenant_id="tenant-bill",
                    repo_roots=(str(repo),),
                )
            )

    assert record.status == JobStatus.SUCCEEDED
    meter.record_job.assert_called_once()
