"""
venruk.intelligence.watch_service — Dashboard-safe watch status adapter.

Provides a thin service boundary between the dashboard surface and the
compute/pipeline layer (ContinuousIntelligenceEngine). The dashboard must
NOT import venruk.pipeline directly (architecture law). This module exposes
a simple status dict without coupling to the engine lifecycle.
"""
from __future__ import annotations

from typing import Any


def get_idle_watch_status() -> dict[str, Any]:
    """Return a default idle WatchStatus dict without importing from pipeline.

    Used by the /v1/api/workspace/live-status endpoint when no engine is
    running. The dashboard calls this to get a safe default status.
    """
    return {
        "state": "idle",
        "last_patch_id": "",
        "last_scan_ms": 0.0,
        "slo_violated": False,
        "watching_path": "",
    }
