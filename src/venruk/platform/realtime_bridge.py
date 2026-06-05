"""FND4 — bridge Face pipeline output to SSE and fleet materializer."""
from __future__ import annotations

from pathlib import Path

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent
from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.fleet.materializer import handle_scan_lifecycle_for_fleet
from venruk.platform.sse import get_scan_event_broadcaster


def publish_snapshot_persisted(snapshot: IntelligenceSnapshot) -> None:
    get_scan_event_broadcaster().publish(
        ScanLifecycleEvent.now(
            "snapshot.persisted",
            scan_id=snapshot.scan_id,
            repo_id=snapshot.repo_id,
            tenant_id=snapshot.tenant_id,
            metadata={"snapshot_id": snapshot.snapshot_id},
        )
    )


def publish_projection_rebuilt(
    *,
    snapshot: IntelligenceSnapshot,
    view_kind: str,
) -> None:
    get_scan_event_broadcaster().publish(
        ScanLifecycleEvent.now(
            "projection.rebuilt",
            scan_id=snapshot.scan_id,
            repo_id=snapshot.repo_id,
            tenant_id=snapshot.tenant_id,
            metadata={"view_kind": view_kind},
        )
    )


def publish_workspace_invalidated(snapshot: IntelligenceSnapshot) -> None:
    get_scan_event_broadcaster().publish(
        ScanLifecycleEvent.now(
            "workspace.invalidated",
            scan_id=snapshot.scan_id,
            repo_id=snapshot.repo_id,
            tenant_id=snapshot.tenant_id,
            metadata={"snapshot_id": snapshot.snapshot_id},
        )
    )


def publish_scan_completed_and_materialize(
    project_root: Path | str,
    snapshot: IntelligenceSnapshot,
) -> None:
    event = ScanLifecycleEvent.now(
        "scan.completed",
        scan_id=snapshot.scan_id,
        repo_id=snapshot.repo_id,
        tenant_id=snapshot.tenant_id,
        progress_pct=100.0,
        metadata={"snapshot_id": snapshot.snapshot_id},
    )
    get_scan_event_broadcaster().publish(event)
    publish_workspace_invalidated(snapshot)
    handle_scan_lifecycle_for_fleet(project_root, event)
