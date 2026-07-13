"""MRP-11 / IR S8 — JetBrains MCP bridge."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from venruk.integrations.jetbrains.mcp_bridge import JetBrainsMCPBridge


def test_mcp_bridge_lists_tools(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    bridge = JetBrainsMCPBridge(root)
    names = {t["name"] for t in bridge.available_tools()}
    assert "venruk_latest_scan" in names


def test_mcp_bridge_workspace_summary(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    with (
        patch("venruk.integrations.jetbrains.mcp_bridge.invoke_tool") as invoke,
        patch("venruk.integrations.jetbrains.mcp_bridge.JetBrainsFindingsClient") as client_cls,
    ):
        client_cls.return_value.summary.return_value = {"finding_count": 0}
        invoke.return_value = {"scan_id": "s1"}
        summary = JetBrainsMCPBridge(root).workspace_summary()
    assert summary["latest_scan"]["scan_id"] == "s1"
