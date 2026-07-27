"""MRP-09 / IF IS7 — workspace build cache."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.workspace.cache import WorkspaceBuildCache, reset_workspace_build_cache
from unittest.mock import MagicMock, patch

from venruk.workspace.cache import WorkspaceBuildCache, reset_workspace_build_cache


def _workspace(root: Path) -> MagicMock:
    ws = MagicMock()
    ws.workspace_id = "ws-test"
    ws.repo_id = root.name
    ws.snapshot_id = "snapshot-test"
    return ws


def test_workspace_cache_hit_within_ttl(tmp_path: Path) -> None:
    reset_workspace_build_cache()
    cache = WorkspaceBuildCache(ttl_s=60.0)
    root = tmp_path / "repo"
    root.mkdir()
    ws = _workspace(root)
    cache.set(root, ws, scan_mode="quick")
    assert cache.get(root, scan_mode="quick") is ws


def test_workspace_cache_miss_after_invalidate(tmp_path: Path) -> None:
    cache = WorkspaceBuildCache(ttl_s=60.0)
    root = tmp_path / "repo"
    root.mkdir()
    cache.set(root, _workspace(root))
    cache.invalidate(root)
    assert cache.get(root) is None


def test_workspace_service_uses_cache(tmp_path: Path) -> None:
    reset_workspace_build_cache()
    root = tmp_path / "repo"
    root.mkdir()
    ws = _workspace(root)

    with patch("venruk.app.workspace_service.IntelligenceRuntimeOrchestrator") as orch_cls:
        orch_cls.return_value.run.return_value = MagicMock()
        with patch("venruk.app.workspace_service.WorkspaceBuilder") as builder_cls:
            builder_cls.return_value.from_run_result.return_value = ws
            with patch("venruk.app.workspace_service.get_runtime_registry") as reg:
                from venruk.app.workspace_service import WorkspaceService

                svc = WorkspaceService()
                first = svc.build(root, persist=False, notify_runtime=False)
                second = svc.build(root, persist=False, notify_runtime=False)

    assert first is second
    assert orch_cls.return_value.run.call_count == 1
