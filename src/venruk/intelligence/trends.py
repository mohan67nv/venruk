"""Trend engine — derives metrics from Trend Store (formal persistence)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.contracts.lifecycle import metrics_from_snapshot
from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
from venruk.contracts.trend_store import TrendStore


def derive_trends(project_root: Path | str, *, limit: int = 20) -> dict[str, Any]:
    """Derive trend series from Trend Store; bootstrap from snapshots if empty."""
    root = Path(project_root).resolve()
    store = TrendStore(root)
    series = store.all_series(limit=limit)
    if any(series.values()):
        return {
            "repository_health": series.get("repository_health", []),
            "risk": series.get("risk_score", []),
            "technical_debt": series.get("technical_debt", []),
            "architecture": series.get("architecture_score", []),
            "benchmarks": series.get("architecture_score", []),
            "momentum": series.get("momentum", []),
            "source": "trend_store",
        }

    # Bootstrap from snapshot history when trend store is empty
    history = SnapshotStore(root).list_recent(limit=limit)
    if not history:
        return {
            "repository_health": [],
            "risk": [],
            "technical_debt": [],
            "architecture": [],
            "benchmarks": [],
            "momentum": [],
            "source": "empty",
        }

    points = [metrics_from_snapshot(s) for s in history]
    return {
        "repository_health": [{"at": s.produced_at.isoformat(), "value": p["repository_health"]} for s, p in zip(history, points)],
        "risk": [{"at": s.produced_at.isoformat(), "value": p["risk_score"]} for s, p in zip(history, points)],
        "technical_debt": [{"at": s.produced_at.isoformat(), "value": p["technical_debt"]} for s, p in zip(history, points)],
        "architecture": [{"at": s.produced_at.isoformat(), "value": p["architecture_score"]} for s, p in zip(history, points)],
        "benchmarks": [{"at": s.produced_at.isoformat(), "value": p["architecture_score"]} for s, p in zip(history, points)],
        "momentum": [{"at": s.produced_at.isoformat(), "value": p["momentum"]} for s, p in zip(history, points)],
        "source": "snapshot_bootstrap",
    }
