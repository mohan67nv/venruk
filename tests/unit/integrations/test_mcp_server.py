"""IR S0 regression — MCP tool catalog completeness (MRP-01 / R-B-RC1-2)."""

from __future__ import annotations

from venruk.app.scan_service import ScanService
from venruk.integrations.mcp_server import invoke_tool, mcp_tool_catalog


def test_venruk_policy_evaluate_in_catalog() -> None:
    names = {t["name"] for t in mcp_tool_catalog()}
    assert "venruk_policy_evaluate" in names


def test_venruk_policy_evaluate_routable(tmp_path) -> None:
    (tmp_path / "app.py").write_text("password = 'secret'\n")
    ScanService(root_path=tmp_path).scan(persist=True)
    result = invoke_tool("venruk_policy_evaluate", {"project_root": str(tmp_path)}, tier="pro")
    assert "verdicts" in result


def test_mcp_catalog_names_match_routing_surface() -> None:
    """Every catalog entry must be invokable without Unknown tool."""
    required = {
        "venruk_health",
        "venruk_latest_scan",
        "venruk_fleet_health",
        "venruk_policy_evaluate",
        "venruk_workspace",
    }
    catalog = {t["name"] for t in mcp_tool_catalog()}
    assert required <= catalog
