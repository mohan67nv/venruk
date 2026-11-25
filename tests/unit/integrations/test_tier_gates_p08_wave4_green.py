"""P-08 Wave 4 — MCP + GitHub App tier gates (INTEL-B2-9 / PR-01)."""

from __future__ import annotations

import pytest

from venruk.integrations.github_app.handler import GitHubAppHandler
from venruk.integrations.mcp_server import invoke_tool
from venruk.platform.entitlements import assert_github_app_allowed, assert_mcp_tool_allowed


def test_mcp_health_allowed_on_free_tier() -> None:
    assert_mcp_tool_allowed("free", "venruk_health")


def test_mcp_scan_blocked_on_free_tier() -> None:
    with pytest.raises(Exception):
        assert_mcp_tool_allowed("free", "venruk_latest_scan")


def test_invoke_tool_returns_entitlement_error_for_free_tier() -> None:
    result = invoke_tool("venruk_latest_scan", {"project_root": "."}, tier="free")
    assert "error" in result
    assert result["feature"] == "graph_intel"


def test_github_app_blocked_on_free_tier() -> None:
    with pytest.raises(Exception):
        assert_github_app_allowed("free")


def test_github_app_handler_skips_when_tier_denied() -> None:
    handler = GitHubAppHandler(".")
    payload = {
        "action": "opened",
        "pull_request": {"number": 1, "head": {"sha": "abc"}},
        "repository": {"owner": {"login": "acme"}, "name": "demo"},
    }
    result = handler.handle_pull_request(payload, billing_tier="free")
    assert result.published is False
    assert result.error is not None
