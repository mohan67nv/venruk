"""FND4 — SSE, scan CRUD, stale policy, fleet materialization."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent
from venruk.fleet.materialized_store import MaterializedFleetStore
from venruk.fleet.materializer import FAN_OUT_LIMITS, FleetMaterializationWorker
from venruk.platform.scan_manager import ScanManager, decode_cursor, encode_cursor
from venruk.platform.sse import ScanEventBroadcaster, reset_scan_event_broadcaster
from venruk.platform.stale_data import StaleDataPolicy, compute_data_freshness
from venruk.workspace import create_workspace


def test_stale_data_policy_fresh_warn_stale() -> None:
    policy = StaleDataPolicy(warn_after_seconds=60, error_after_seconds=120)
    from datetime import UTC, datetime, timedelta

    fresh = compute_data_freshness(datetime.now(UTC) - timedelta(seconds=30), policy=policy)
    warn = compute_data_freshness(datetime.now(UTC) - timedelta(seconds=90), policy=policy)
    stale = compute_data_freshness(datetime.now(UTC) - timedelta(seconds=200), policy=policy)
    assert fresh and fresh["status"] == "fresh"
    assert warn and warn["status"] == "warn"
    assert stale and stale["status"] == "stale"


def test_scan_manager_cursor_pagination_roundtrip() -> None:
    scan_id = "scan-abc123"
    cursor = encode_cursor(scan_id)
    assert decode_cursor(cursor) == scan_id


def test_sse_broadcaster_delivers_tenant_scoped_events() -> None:
    reset_scan_event_broadcaster()
    broadcaster = ScanEventBroadcaster()
    received: list[ScanLifecycleEvent] = []

    async def run() -> None:
        async def consume() -> None:
            async for event in broadcaster.subscribe("tenant-a"):
                received.append(event)
                return

        consumer = asyncio.create_task(consume())
        await asyncio.sleep(0.01)
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.completed",
                scan_id="scan-1",
                repo_id="repo-a",
                tenant_id="tenant-a",
            )
        )
        await asyncio.wait_for(consumer, timeout=2.0)

    asyncio.run(run())
    assert received[0].event_type == "scan.completed"


def test_fleet_materializer_updates_repo_and_portfolio(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    event = ScanLifecycleEvent.now(
        "scan.completed",
        scan_id=ws.scan_id,
        repo_id=ws.repo_id,
        tenant_id="default",
        metadata={"snapshot_id": "snap-1"},
    )
    worker = FleetMaterializationWorker(root, debounce_seconds=0.01)
    result = worker.on_scan_completed(event)
    assert result.repo_id == ws.repo_id
    store = MaterializedFleetStore(root)
    repo_summary = store.get_repo(ws.repo_id)
    assert repo_summary is not None
    assert repo_summary.status == "current"
    portfolio = worker.recompute_portfolio("default")
    assert portfolio.repo_count >= 1


def test_scan_failure_isolates_single_repo(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    store = MaterializedFleetStore(root)
    worker = FleetMaterializationWorker(root, debounce_seconds=0.01)
    worker.on_scan_completed(
        ScanLifecycleEvent.now(
            "scan.completed",
            scan_id="scan-ok",
            repo_id="repo-ok",
            tenant_id="org-1",
        )
    )
    worker.on_scan_failed(
        ScanLifecycleEvent.now(
            "scan.failed",
            scan_id="scan-bad",
            repo_id="repo-bad",
            tenant_id="org-1",
            metadata={"error": "timeout"},
        )
    )
    ok = store.get_repo("repo-ok")
    bad = store.get_repo("repo-bad")
    assert ok is not None and ok.status == "current"
    assert bad is not None and bad.status == "stale"
    assert bad.error == "timeout"


def test_fan_out_limits_defined() -> None:
    assert FAN_OUT_LIMITS["single_job"] == 1_000
    assert FAN_OUT_LIMITS["sharded"] == 10_000


def test_scan_complete_pipeline_gate(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """FND4 gate: scan completes → SSE event → fleet materialized summary."""
    root = tmp_path / "repo"
    root.mkdir()
    reset_scan_event_broadcaster()
    broadcaster = ScanEventBroadcaster()
    monkeypatch.setattr("venruk.platform.scan_manager.get_scan_event_broadcaster", lambda: broadcaster)

    captured: list[ScanLifecycleEvent] = []

    def on_complete(event: ScanLifecycleEvent) -> None:
        captured.append(event)
        from venruk.fleet.materializer import handle_scan_lifecycle_for_fleet

        handle_scan_lifecycle_for_fleet(root, event)

    class _Snapshot:
        snapshot_id = "snap-gate"
        scan_id = "scan-gate"
        repo_id = "repo-gate"
        tenant_id = "default"

    class _Bundle:
        snapshot = _Snapshot()

    monkeypatch.setattr(
        "venruk.app.face_service.FaceService",
        lambda: type("FS", (), {"build": lambda self, *a, **k: _Bundle()})(),
    )

    manager = ScanManager(root)
    job = manager.trigger_scan(
        tenant_id="default",
        repo_id="repo-gate",
        on_complete=on_complete,
    )
    manager._running[job.scan_id].join(timeout=30)
    updated = manager.get(job.scan_id)
    assert updated is not None
    assert updated.status.value == "completed"
    assert any(e.event_type == "scan.completed" for e in captured)
    store = MaterializedFleetStore(root)
    assert store.get_repo("repo-gate") is not None
    portfolio = FleetMaterializationWorker(root).recompute_portfolio("default")
    assert portfolio.repo_count >= 1
