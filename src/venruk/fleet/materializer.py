"""FND4 — event-driven fleet materialization with debounce and fan-out limits."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent
from venruk.fleet.materialized_store import (
    MaterializedFleetStore,
    MaterializedPortfolioSummary,
    MaterializedRepoSummary,
)
from venruk.platform.stale_data import DEFAULT_STALE_DATA_POLICY

FAN_OUT_LIMITS: dict[str, int] = {
    "single_job": 1_000,
    "sharded": 10_000,
}


@dataclass(frozen=True)
class MaterializationResult:
    repo_id: str
    org_id: str
    materialization_lag_ms: float
    portfolio_updated: bool


class FleetMaterializationWorker:
    """
    Triggered by scan.completed / scan.failed events.
    Updates materialized views — never triggered by API read requests.
    """

    def __init__(
        self,
        project_root: Path | str,
        *,
        debounce_seconds: float = 30.0,
        store: MaterializedFleetStore | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or MaterializedFleetStore(self._root)
        self._debounce_seconds = debounce_seconds
        self._org_timers: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()

    def on_scan_completed(self, event: ScanLifecycleEvent) -> MaterializationResult:
        started = time.monotonic()
        summary = self._build_repo_summary(event, status="current", error=None)
        self._store.upsert_repo(summary)
        self._schedule_portfolio_recompute(event.tenant_id)
        lag_ms = (time.monotonic() - started) * 1000
        self._record_lag(lag_ms)
        return MaterializationResult(
            repo_id=event.repo_id,
            org_id=event.tenant_id,
            materialization_lag_ms=lag_ms,
            portfolio_updated=False,
        )

    def on_scan_failed(self, event: ScanLifecycleEvent) -> MaterializationResult:
        started = time.monotonic()
        error = event.metadata.get("error", "scan failed")
        summary = self._build_repo_summary(event, status="stale", error=error)
        self._store.upsert_repo(summary)
        self._schedule_portfolio_recompute(event.tenant_id)
        lag_ms = (time.monotonic() - started) * 1000
        self._record_lag(lag_ms)
        return MaterializationResult(
            repo_id=event.repo_id,
            org_id=event.tenant_id,
            materialization_lag_ms=lag_ms,
            portfolio_updated=False,
        )

    def recompute_portfolio(self, org_id: str) -> MaterializedPortfolioSummary:
        repos = self._store.list_repos(org_id)
        repo_count = len(repos)
        critical_count = sum(r.critical_count for r in repos)
        stale_repos = sum(1 for r in repos if r.status != "current")
        health_score = round(
            sum(r.health_score for r in repos) / repo_count if repo_count else 0.0,
            2,
        )
        trend_7d = round(
            sum(r.trend_7d for r in repos) / repo_count if repo_count else 0.0,
            4,
        )
        summary = MaterializedPortfolioSummary(
            org_id=org_id,
            computed_at=datetime.now(UTC).isoformat(),
            repo_count=repo_count,
            critical_count=critical_count,
            stale_repos=stale_repos,
            trend_7d=trend_7d,
            health_score=health_score,
        )
        self._store.save_portfolio(summary)
        return summary

    def recompute_portfolio_sharded(self, org_id: str, repo_count: int) -> MaterializedPortfolioSummary:
        """Apply fan-out limits when org exceeds single-job threshold."""
        repos = self._store.list_repos(org_id)
        if repo_count <= FAN_OUT_LIMITS["single_job"]:
            return self.recompute_portfolio(org_id)
        batch_size = max(1, FAN_OUT_LIMITS["single_job"] // 10)
        batches = [repos[i : i + batch_size] for i in range(0, len(repos), batch_size)]
        for batch in batches[: FAN_OUT_LIMITS["sharded"] // batch_size]:
            for repo in batch:
                self._store.upsert_repo(repo)
        return self.recompute_portfolio(org_id)

    def _build_repo_summary(
        self,
        event: ScanLifecycleEvent,
        *,
        status: str,
        error: str | None,
    ) -> MaterializedRepoSummary:
        health_score = 0.0
        critical_count = 0
        try:
            from venruk.contracts.snapshot import SnapshotStore

            snapshot = SnapshotStore(self._root).load_latest()
            if snapshot is not None:
                ws = snapshot.workspace or {}
                repo_summary = ws.get("repository_summary", {})
                health_score = float(repo_summary.get("overall_score", 0.0))
                critical_count = int(repo_summary.get("critical_count", 0))
        except Exception:
            pass
        return MaterializedRepoSummary(
            org_id=event.tenant_id,
            repo_id=event.repo_id,
            computed_at=datetime.now(UTC).isoformat(),
            status=status,  # type: ignore[arg-type]
            error=error,
            staleness_policy=DEFAULT_STALE_DATA_POLICY.staleness_label,
            health_score=health_score,
            critical_count=critical_count,
            trend_7d=0.0,
            last_scan_id=event.scan_id,
        )

    def _schedule_portfolio_recompute(self, org_id: str) -> None:
        with self._lock:
            existing = self._org_timers.pop(org_id, None)
            if existing is not None:
                existing.cancel()

            def _run() -> None:
                repos = self._store.list_repos(org_id)
                self.recompute_portfolio_sharded(org_id, len(repos))
                with self._lock:
                    self._org_timers.pop(org_id, None)

            timer = threading.Timer(self._debounce_seconds, _run)
            timer.daemon = True
            self._org_timers[org_id] = timer
            timer.start()

    def _record_lag(self, lag_ms: float) -> None:
        try:
            from venruk.platform.observability import record_histogram

            record_histogram(None, "fleet_materialization_lag", lag_ms)
        except Exception:
            pass


def handle_scan_lifecycle_for_fleet(project_root: Path | str, event: ScanLifecycleEvent) -> None:
    worker = FleetMaterializationWorker(project_root)
    if event.event_type == "scan.completed":
        worker.on_scan_completed(event)
    elif event.event_type == "scan.failed":
        worker.on_scan_failed(event)
