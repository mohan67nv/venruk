"""
FND6 — performance gate tests.

These are CI BUILD FAILURES — if any assertion fails, the build is red.
They measure real latencies against published SLO thresholds.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable


def percentile(values: list[float], p: int) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = int(len(sorted_vals) * p / 100)
    return sorted_vals[min(idx, len(sorted_vals) - 1)]


def measure_latency(fn: Callable[[], None], n: int) -> list[float]:
    latencies: list[float] = []
    for _ in range(n):
        t0 = time.monotonic()
        fn()
        latencies.append((time.monotonic() - t0) * 1000)
    return latencies


def test_snapshot_store_read_p99(tmp_path: Path) -> None:
    """Build fails if snapshot store load > 100ms p99."""
    from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
    from venruk.workspace import create_workspace

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws)
    store = SnapshotStore(tmp_path)
    store.save(snapshot)

    latencies = measure_latency(lambda: store.load_latest(), n=50)
    p99 = percentile(latencies, 99)
    assert p99 < 100, f"SLO breach: snapshot store load p99={p99:.1f}ms (limit 100ms)"


def test_search_index_p99(tmp_path: Path) -> None:
    """Build fails if search index query > 200ms p99."""
    from venruk.search.index import SearchIndex
    from venruk.workspace import create_workspace

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password = 'x'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    index = SearchIndex()
    index.index_workspace(ws)

    latencies = measure_latency(lambda: index.search("password"), n=50)
    p99 = percentile(latencies, 99)
    assert p99 < 200, f"SLO breach: search p99={p99:.1f}ms (limit 200ms)"


def test_fleet_portfolio_summary_p95(tmp_path: Path) -> None:
    """Build fails if materialized fleet portfolio summary read > 200ms p95."""
    from datetime import UTC, datetime

    from venruk.fleet.materialized_store import (
        MaterializedFleetStore,
        MaterializedPortfolioSummary,
    )

    store = MaterializedFleetStore(tmp_path)
    summary = MaterializedPortfolioSummary(
        org_id="org-perf",
        repo_count=1000,
        critical_count=120,
        stale_repos=5,
        trend_7d=-0.5,
        health_score=0.92,
        computed_at=datetime.now(UTC).isoformat(),
    )
    store.save_portfolio(summary)

    latencies = measure_latency(lambda: store.get_portfolio("org-perf"), n=50)
    p95 = percentile(latencies, 95)
    assert p95 < 200, f"SLO breach: fleet portfolio read p95={p95:.1f}ms (limit 200ms)"


def test_diff_engine_p95(tmp_path: Path) -> None:
    """Build fails if DiffEngine.compute > 5000ms p95."""
    from venruk.contracts.snapshot import IntelligenceSnapshot
    from venruk.workspace import create_workspace
    from venruk.workspace.diff import DiffEngine

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snap_a = IntelligenceSnapshot.from_workspace(ws)
    snap_b = IntelligenceSnapshot.from_workspace(ws)

    latencies = measure_latency(lambda: DiffEngine.compute(snap_a, snap_b), n=30)
    p95 = percentile(latencies, 95)
    assert p95 < 5000, f"SLO breach: diff p95={p95:.1f}ms (limit 5000ms)"


def test_notification_store_write_p95(tmp_path: Path) -> None:
    """Build fails if notification append > 50ms p95."""
    from datetime import UTC, datetime

    from venruk.platform.notifications import Notification, NotificationStore

    store = NotificationStore(tmp_path)
    n = Notification(
        notification_id="perf-notif",
        tenant_id="t1",
        trigger="scan.completed",
        title="Scan done",
        body="body",
        created_at=datetime.now(UTC).isoformat(),
    )
    latencies = measure_latency(lambda: store.append(n), n=30)
    p95 = percentile(latencies, 95)
    assert p95 < 50, f"SLO breach: notification write p95={p95:.1f}ms (limit 50ms)"


def test_trend_forecast_p99(tmp_path: Path) -> None:
    """Build fails if TrendForecast computation > 10ms p99."""
    from venruk.intelligence.forecasting import forecast_metric

    history = [float(100 - i * 0.5) for i in range(30)]
    latencies = measure_latency(
        lambda: forecast_metric("critical_findings", history, target_value=0.0),
        n=100,
    )
    p99 = percentile(latencies, 99)
    assert p99 < 10, f"SLO breach: forecast p99={p99:.2f}ms (limit 10ms)"
