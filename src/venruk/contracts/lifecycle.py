"""Face-scoped lifecycle hooks on canonical persistence."""
from __future__ import annotations

from typing import Any

from venruk.contracts.event_log import ScanEventLog
from venruk.contracts.events import FaceEvent, FaceEventType
from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.contracts.trend_store import TrendStore


def metrics_from_snapshot(snapshot: IntelligenceSnapshot) -> dict[str, Any]:
    ws = snapshot.workspace
    summary = ws.get("repository_summary", {})
    health = ws.get("health", {})
    return {
        "repository_health": health.get("status", "unknown"),
        "risk_score": summary.get("critical_count", 0) * 10 + summary.get("high_count", 0) * 5,
        "technical_debt": summary.get("finding_count", 0),
        "architecture_score": summary.get("overall_score", 0.0),
        "momentum": "stable",
    }


def on_snapshot_persisted(
    project_root: Any,
    snapshot: IntelligenceSnapshot,
    *,
    event_log: ScanEventLog | None = None,
    trend_store: TrendStore | None = None,
) -> FaceEvent:
    """Record snapshot persistence — trend point + event log entry."""
    from pathlib import Path

    root = Path(project_root).resolve()
    log = event_log or ScanEventLog(root)
    trends = trend_store or TrendStore(root)
    metrics = metrics_from_snapshot(snapshot)
    trends.append(snapshot.snapshot_id, metrics, produced_at=snapshot.produced_at)
    event = FaceEvent(
        event_type=FaceEventType.SNAPSHOT_PERSISTED,
        snapshot_id=snapshot.snapshot_id,
        tenant_id=snapshot.tenant_id,
        repo_id=snapshot.repo_id,
        scan_id=snapshot.scan_id,
        payload={"content_hash": snapshot.content_hash, "metrics": metrics},
        produced_at=snapshot.produced_at,
    )
    log.append(event)
    return event
