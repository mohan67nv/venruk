"""MRP-07 / IR S6 — Runtime bridge workspace cache."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.integrations.runtime.bridge import RuntimeIntegrationBridge


def test_runtime_cache_reuses_workspace_within_ttl(tmp_path) -> None:
    bridge = RuntimeIntegrationBridge(workspace_cache_ttl_s=60.0)
    bridge.set_project_root(tmp_path)
    calls = 0

    def fake_build(*args, **kwargs):
        nonlocal calls
        calls += 1
        return MagicMock(workspace_id="ws-1", findings=())

    with patch("venruk.integrations.runtime.bridge.WorkspaceService") as svc_cls:
        svc_cls.return_value.build.side_effect = fake_build
        bridge._workspace()
        bridge._workspace()
    assert calls == 1


def test_runtime_cache_invalidates_on_workspace_created(tmp_path) -> None:
    bridge = RuntimeIntegrationBridge(workspace_cache_ttl_s=60.0)
    bridge.set_project_root(tmp_path)
    bridge._workspace_cache[str(tmp_path.resolve())] = MagicMock(workspace=MagicMock(), built_at=0.0)
    bridge.invalidate_workspace_cache(tmp_path)
    assert str(tmp_path.resolve()) not in bridge._workspace_cache


def test_ten_events_use_cache(tmp_path) -> None:
    bridge = RuntimeIntegrationBridge(workspace_cache_ttl_s=60.0)
    bridge.set_project_root(tmp_path)
    calls = 0

    def fake_build(*args, **kwargs):
        nonlocal calls
        calls += 1
        return MagicMock(workspace_id="ws-1", findings=())

    with patch("venruk.integrations.runtime.bridge.WorkspaceService") as svc_cls:
        svc_cls.return_value.build.side_effect = fake_build
        for _ in range(10):
            bridge._workspace()
    assert calls == 1
