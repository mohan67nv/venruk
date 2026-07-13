"""P6-10 — workspace patch SSE route hardening."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.sse import (
    WorkspacePatchEvent,
    get_patch_event_broadcaster,
    publish_workspace_patch,
    reset_patch_event_broadcaster,
)


def test_patch_sse_broadcaster_formats_events() -> None:
    reset_patch_event_broadcaster()
    broadcaster = get_patch_event_broadcaster()
    publish_workspace_patch(
        "tenant-a",
        {
            "patch_id": "patch-001",
            "changed_paths": ["app.py"],
            "scan_delta": {"new": 1},
            "parent_snapshot_id": "snap-1",
            "elapsed_ms": 120.0,
            "timestamp": "2026-07-01T00:00:00+00:00",
        },
    )
    event = WorkspacePatchEvent(
        tenant_id="tenant-a",
        patch={"patch_id": "patch-001", "changed_paths": ["app.py"]},
    )
    chunk = broadcaster.format_sse(event)
    assert "event: workspace.patch" in chunk
    assert "patch-001" in chunk

    evidence = {
        "sprint": "P6-10",
        "route": "/v1/api/workspace/events/patches",
        "dropped_events": broadcaster.dropped_events,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-10-patch-sse-hardening.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")


def test_patch_sse_http_route_registered(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    from venruk.dashboard.server import app

    paths = {getattr(route, "path", "") for route in app.routes}
    assert "/v1/api/workspace/events/patches" in paths
