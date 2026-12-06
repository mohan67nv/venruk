"""MCP golden path — explain, impact, policy (MRP-04 / P3-S3)."""

from __future__ import annotations

from venruk.app.scan_service import ScanService
from venruk.integrations.mcp_server import invoke_tool, mcp_tool_catalog


def test_mcp_explain_and_impact_after_scan(tmp_path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("password = 'super_secret_value_here'\n")

    result = ScanService(root_path=root).scan(persist=True)
    assert result.findings
    finding_id = result.findings[0].id

    explain = invoke_tool(
        "venruk_explain",
        {"project_root": str(root), "finding_id": finding_id},
        tier="pro",
    )
    assert explain.get("found") is True
    assert explain.get("title")

    impact = invoke_tool(
        "venruk_impact",
        {"project_root": str(root), "finding_id": finding_id},
        tier="pro",
    )
    assert impact.get("found") is True
    assert impact.get("blast_radius") in ("high", "medium", "low")


def test_mcp_golden_path_tools_in_catalog() -> None:
    names = {t["name"] for t in mcp_tool_catalog()}
    assert {"venruk_explain", "venruk_impact", "venruk_policy_evaluate"} <= names
