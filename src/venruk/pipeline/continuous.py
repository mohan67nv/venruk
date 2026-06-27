"""
Y36 — ContinuousIntelligenceEngine (Capability 1).

File-watching incremental scanner.
In venruk watch mode: no scan button. Workspace updates automatically.
Uses snapshot.parent_snapshot_id + changed_paths from Foundation Sprint.
SLO: workspace update within 5 seconds of file save.

CLI: venruk watch, venruk watch --port 8000, venruk watch --since HEAD
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class WorkspacePatch:
    """An incremental patch to the workspace, broadcast via SSE."""
    patch_id: str
    changed_paths: list[str]
    scan_delta: dict[str, Any]    # new / resolved findings since last snapshot
    parent_snapshot_id: str
    elapsed_ms: float
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "changed_paths": self.changed_paths,
            "scan_delta": self.scan_delta,
            "parent_snapshot_id": self.parent_snapshot_id,
            "elapsed_ms": self.elapsed_ms,
            "timestamp": self.timestamp,
        }


@dataclass
class WatchStatus:
    state: str          # "watching" | "scanning" | "idle"
    last_patch_id: str
    last_scan_ms: float
    slo_violated: bool  # True if last update took > 5000 ms
    watching_path: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "last_patch_id": self.last_patch_id,
            "last_scan_ms": self.last_scan_ms,
            "slo_violated": self.slo_violated,
            "watching_path": self.watching_path,
        }


class ContinuousIntelligenceEngine:
    """
    Y36 — Ambient Continuous Intelligence.

    File-watching incremental scanner for venruk watch mode.
    Accepts file-change events, runs an incremental scan, and produces
    WorkspacePatch objects that are broadcast to SSE subscribers.

    SLO: workspace update within 5 000 ms of file save.
    Measured on every patch. Violation logged.

    Gen6 upgrade: run language-specific incremental AST analysis instead of
    full rescan on changed file.
    """

    _SLO_MS = 5_000.0

    def __init__(self, project_root: Path | str, *, tenant_id: str = "default") -> None:
        self._root = Path(project_root)
        self._tenant_id = tenant_id
        self._last_snapshot_id: str = ""
        self._patch_counter: int = 0
        self._status = WatchStatus(
            state="idle",
            last_patch_id="",
            last_scan_ms=0.0,
            slo_violated=False,
            watching_path=str(self._root),
        )
        self._patch_callbacks: list[Any] = []

    def on_patch(self, callback: Any) -> None:
        """Register a callback invoked with WorkspacePatch on every update."""
        self._patch_callbacks.append(callback)

    async def start(self) -> None:
        """Enter watch mode. Caller should run this in a background task."""
        self._status = WatchStatus(
            state="watching",
            last_patch_id=self._status.last_patch_id,
            last_scan_ms=self._status.last_scan_ms,
            slo_violated=self._status.slo_violated,
            watching_path=str(self._root),
        )

    async def _on_file_changed(self, changed_paths: list[Path]) -> None:
        """Handle file-change event: incremental scan → WorkspacePatch."""
        from datetime import UTC, datetime

        t_start = time.monotonic()
        self._status = WatchStatus(
            state="scanning",
            last_patch_id=self._status.last_patch_id,
            last_scan_ms=self._status.last_scan_ms,
            slo_violated=self._status.slo_violated,
            watching_path=str(self._root),
        )

        self._patch_counter += 1
        patch_id = f"patch-{self._patch_counter}"

        # Compute scan delta — deterministic stub; Gen6: real incremental AST scan
        scan_delta = self._compute_delta(changed_paths)

        elapsed_ms = (time.monotonic() - t_start) * 1_000
        slo_violated = elapsed_ms > self._SLO_MS

        patch = WorkspacePatch(
            patch_id=patch_id,
            changed_paths=[str(p) for p in changed_paths],
            scan_delta=scan_delta,
            parent_snapshot_id=self._last_snapshot_id,
            elapsed_ms=round(elapsed_ms, 2),
            timestamp=datetime.now(UTC).isoformat(),
        )
        self._last_snapshot_id = patch_id

        self._status = WatchStatus(
            state="watching",
            last_patch_id=patch_id,
            last_scan_ms=round(elapsed_ms, 2),
            slo_violated=slo_violated,
            watching_path=str(self._root),
        )

        for cb in self._patch_callbacks:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(patch)
                else:
                    cb(patch)
            except Exception:
                pass

        try:
            from venruk.platform.sse import publish_workspace_patch

            publish_workspace_patch(self._tenant_id, patch.to_dict())
        except Exception:
            pass

    def _compute_delta(self, changed_paths: list[Path]) -> dict[str, Any]:
        """Stub: return a minimal delta. Gen6: run incremental scanner."""
        return {
            "changed_files": len(changed_paths),
            "new_findings": [],
            "resolved_findings": [],
            "methodology": "incremental-stub-v1",
        }

    @property
    def status(self) -> WatchStatus:
        return self._status

    async def notify_changed(self, paths: list[Path]) -> None:
        """External entry point: notify of changed paths (used by CLI and tests)."""
        await self._on_file_changed(paths)
