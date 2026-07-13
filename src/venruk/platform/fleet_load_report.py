"""P6-3 — fleet load test report builder."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


DEFAULT_BOTTLENECKS: tuple[dict[str, str], ...] = (
    {
        "component": "job_orchestrator",
        "note": "ThreadPoolExecutor bounded by fleet.parallel_workers (default 8)",
    },
    {
        "component": "store_index",
        "note": "Staleness monitor reads index.json only — no full scan artifact load",
    },
    {
        "component": "analyze_incremental",
        "note": "scan=False path skips DiscoveryStage/ScannerStage — Gen1–Gen3 only",
    },
)


def build_fleet_load_report(
    *,
    job_type: str,
    repo_count: int,
    wall_time_seconds: float,
    completed: int,
    failed: int,
    batch_mode: str,
    parallel_workers: int,
    analyze_budget_seconds: int = 60,
    bottlenecks: tuple[dict[str, str], ...] | None = None,
) -> dict[str, Any]:
    """Build standardized P6-3 fleet load evidence payload."""
    status = "passed" if failed == 0 and wall_time_seconds <= analyze_budget_seconds else "failed"
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-3",
        "job_type": job_type,
        "repo_count": repo_count,
        "wall_time_seconds": round(wall_time_seconds, 3),
        "completed": completed,
        "failed": failed,
        "batch_mode": batch_mode,
        "parallel_workers": parallel_workers,
        "analyze_budget_seconds": analyze_budget_seconds,
        "bottlenecks": list(bottlenecks or DEFAULT_BOTTLENECKS),
        "status": status,
    }
