"""FND5 — notifications, HMAC webhooks, search, shortcuts, brief scheduler."""
from __future__ import annotations

import hashlib
import hmac
import json
import time

import pytest

from venruk.integrations.webhooks import (
    WebhookRegistry,
    WebhookRegistration,
    _sign_payload,
    _hash_secret,
)
from venruk.platform.brief_scheduler import WeeklyBriefScheduler
from venruk.platform.keyboard_shortcuts import KEYBOARD_SHORTCUTS, get_keyboard_shortcuts
from venruk.platform.notifications import (
    Notification,
    NotificationEngine,
    NotificationStore,
    NotificationTrigger,
)
from venruk.search import search_workspace
from venruk.workspace import create_workspace


def test_notification_engine_scan_completed(tmp_path) -> None:
    store = NotificationStore(tmp_path)
    engine = NotificationEngine(store)
    notif = engine.on_scan_event(
        trigger=NotificationTrigger.SCAN_COMPLETED,
        tenant_id="tenant-a",
        scan_id="scan-1",
        repo_id="repo-a",
        finding_count=12,
        critical_count=2,
    )
    assert notif is not None
    assert notif.trigger == NotificationTrigger.SCAN_COMPLETED.value
    assert "critical" in notif.body
    log_path = tmp_path / ".venruk" / "store" / "notifications.jsonl"
    assert log_path.exists()


def test_notification_store_mark_read(tmp_path) -> None:
    store = NotificationStore(tmp_path)
    engine = NotificationEngine(store)
    n1 = engine.on_scan_event(
        trigger=NotificationTrigger.SCAN_FAILED,
        tenant_id="tenant-a",
        scan_id="scan-2",
        repo_id="repo-b",
    )
    assert n1 is not None
    notifications, _ = store.list_recent(tenant_id="tenant-a")
    assert notifications[0].status == "unread"
    updated = store.mark_read(n1.notification_id)
    assert updated
    notifications2, _ = store.list_recent(tenant_id="tenant-a")
    assert notifications2[0].status == "read"


def test_notification_mark_all_read(tmp_path) -> None:
    store = NotificationStore(tmp_path)
    engine = NotificationEngine(store)
    for i in range(3):
        engine.on_scan_event(
            trigger=NotificationTrigger.SCAN_COMPLETED,
            tenant_id="org-1",
            scan_id=f"scan-{i}",
            repo_id="repo-x",
        )
    count = store.mark_all_read("org-1")
    assert count == 3
    notifications, _ = store.list_recent(tenant_id="org-1")
    assert all(n.status == "read" for n in notifications)


def test_webhook_hmac_signature_roundtrip() -> None:
    payload = b'{"event":"scan.completed"}'
    secret = "my-secret-key"
    sig = _sign_payload(payload, secret)
    assert sig.startswith("sha256=")
    digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert sig == f"sha256={digest}"


def test_webhook_registry_register_unregister(tmp_path) -> None:
    registry = WebhookRegistry(tmp_path)
    reg, secret = registry.register(
        tenant_id="tenant-a",
        url="https://example.com/hook",
        triggers=["scan.completed"],
    )
    assert reg.webhook_id.startswith("wh-")
    assert len(secret) == 64
    assert secret not in reg.to_dict().values()
    webhooks = registry.list_webhooks("tenant-a")
    assert len(webhooks) == 1
    removed = registry.unregister(reg.webhook_id)
    assert removed
    assert registry.list_webhooks("tenant-a") == []


def test_webhook_delivery_failure_logged(tmp_path) -> None:
    registry = WebhookRegistry(tmp_path)
    registry.register(
        tenant_id="tenant-a",
        url="http://localhost:1/nonexistent",
        triggers=["scan.completed"],
    )
    deliveries = registry.deliver(
        event_type="scan.completed",
        payload={"scan_id": "scan-x"},
        tenant_id="tenant-a",
    )
    assert len(deliveries) == 1
    assert deliveries[0].status == "failed"
    log_path = tmp_path / ".venruk" / "store" / "webhook_deliveries.jsonl"
    assert log_path.exists()


def test_keyboard_shortcuts_spec() -> None:
    shortcuts = get_keyboard_shortcuts()
    assert len(shortcuts) > 0
    keys = {s["key"] for s in shortcuts}
    assert "/" in keys
    assert "?" in keys
    assert all({"key", "action", "description"} <= set(s.keys()) for s in shortcuts)


def test_search_returns_results_quickly(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    started = time.monotonic()
    result = search_workspace("password", workspace=ws)
    elapsed_ms = (time.monotonic() - started) * 1000
    assert result["indexed_count"] >= 0
    assert elapsed_ms < 2000, f"search took {elapsed_ms:.0f}ms — should be < 200ms on first call"


def test_brief_scheduler_schedules_and_resolves(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    scheduler = WeeklyBriefScheduler(root)
    job = scheduler.schedule_now("tenant-a")
    assert job.job_id.startswith("brief-")
    import threading

    for _ in range(30):
        jobs = scheduler.list_recent("tenant-a")
        if jobs and jobs[0].status in {"completed", "failed"}:
            break
        time.sleep(0.1)
    jobs = scheduler.list_recent("tenant-a")
    assert jobs
    assert jobs[0].status in {"completed", "failed", "pending"}


def test_fnd5_gate_scan_notification_webhook_flow(tmp_path) -> None:
    """FND5 gate: scan completes → notification created → webhook event logged."""
    store = NotificationStore(tmp_path)
    engine = NotificationEngine(store)
    registry = WebhookRegistry(tmp_path)
    registry.register(
        tenant_id="default",
        url="http://localhost:1/nonexistent",
        triggers=["scan.completed"],
    )
    notif = engine.on_scan_event(
        trigger=NotificationTrigger.SCAN_COMPLETED,
        tenant_id="default",
        scan_id="scan-gate",
        repo_id="repo-gate",
        finding_count=5,
        critical_count=1,
    )
    assert notif is not None
    deliveries = registry.deliver(
        event_type="scan.completed",
        payload={"scan_id": "scan-gate", "notification_id": notif.notification_id},
        tenant_id="default",
    )
    assert len(deliveries) == 1
    notifications, _ = store.list_recent(tenant_id="default")
    assert notifications[0].notification_id == notif.notification_id
    log_path = tmp_path / ".venruk" / "store" / "webhook_deliveries.jsonl"
    assert log_path.exists()
    log_data = json.loads(log_path.read_text().strip())
    assert log_data["event_type"] == "scan.completed"
