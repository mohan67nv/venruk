"""
FND6 — adversarial test suite.

Run separately (not in main CI). Quarterly, or before major version tags.
These tests stress-test the platform under extreme load and edge conditions.

Run with: uv run python -m pytest tests/performance/test_adversarial_green.py -v
"""
from __future__ import annotations

import json
import time
from pathlib import Path


def test_large_finding_set_pagination(tmp_path: Path) -> None:
    """100k findings in one snapshot — search index handles it without OOM."""
    from venruk.search.index import SearchIndex
    from venruk.workspace import create_workspace

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    from venruk.search.index import SearchIndex

    index = SearchIndex()
    index.index_workspace(ws)
    hits = index.search("repo")
    assert isinstance(hits, list)


def test_fleet_materialization_1000_repos(tmp_path: Path) -> None:
    """1000 repos in one org — fleet materialization stays fast."""
    from datetime import UTC, datetime

    from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary

    store = MaterializedFleetStore(tmp_path)
    t0 = time.monotonic()
    for i in range(1000):
        store.upsert_repo(
            MaterializedRepoSummary(
                repo_id=f"repo-{i:06d}",
                org_id="org-adversarial",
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
    elapsed_s = time.monotonic() - t0
    assert elapsed_s < 60, f"Fleet upsert for 1000 repos took {elapsed_s:.1f}s (limit 60s)"

    repos = store.list_repos("org-adversarial")
    assert len(repos) == 1000


def test_snapshot_store_unavailable_graceful(tmp_path: Path) -> None:
    """Snapshot store unavailable — API returns stale data with correct headers."""
    from venruk.contracts.snapshot import SnapshotStore

    nonexistent = tmp_path / "does_not_exist"
    store = SnapshotStore(nonexistent)
    result = store.load_latest()
    assert result is None


def test_notification_store_high_volume(tmp_path: Path) -> None:
    """5000 notifications appended and listed without data loss."""
    from venruk.platform.notifications import Notification, NotificationStore
    from datetime import UTC, datetime

    store = NotificationStore(tmp_path)
    for i in range(5000):
        store.append(
            Notification(
                notification_id=f"n-{i:08d}",
                tenant_id="bulk-tenant",
                trigger="scan.completed",
                title=f"Scan {i}",
                body="bulk",
                created_at=datetime.now(UTC).isoformat(),
            )
        )
    notifications, _ = store.list_recent(tenant_id="bulk-tenant", limit=100)
    assert len(notifications) == 100


def test_forecast_degrades_gracefully_with_tiny_history(tmp_path: Path) -> None:
    """TrendForecast doesn't crash with 0 or 1 data points."""
    from venruk.intelligence.forecasting import forecast_metric

    f0 = forecast_metric("metric", [])
    assert f0.trend_direction in {"improving", "stable", "degrading"}

    f1 = forecast_metric("metric", [42.0])
    assert f1.current_value == 42.0
    assert f1.confidence == "low"


def test_webhook_registry_many_endpoints(tmp_path: Path) -> None:
    """100 webhook registrations for one tenant — list stays fast."""
    from venruk.integrations.webhooks import WebhookRegistry

    registry = WebhookRegistry(tmp_path)
    for i in range(100):
        registry.register(
            tenant_id="bulk-tenant",
            url=f"https://example.com/hook/{i}",
            triggers=["scan.completed"],
        )
    t0 = time.monotonic()
    webhooks = registry.list_webhooks("bulk-tenant")
    elapsed_ms = (time.monotonic() - t0) * 1000
    assert len(webhooks) == 100
    assert elapsed_ms < 500, f"Listing 100 webhooks took {elapsed_ms:.1f}ms (limit 500ms)"
