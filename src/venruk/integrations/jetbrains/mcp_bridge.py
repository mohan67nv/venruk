"""JetBrains ↔ MCP bridge — MRP-11 / IR S8."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.integrations.jetbrains.client import JetBrainsFindingsClient
from venruk.integrations.mcp_server import invoke_tool, mcp_tool_catalog


class JetBrainsMCPBridge:
    """Route IDE actions through the MCP tool surface (beta)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def available_tools(self) -> list[dict[str, Any]]:
        return mcp_tool_catalog()

    def explain_finding(self, finding_id: str, *, query: str = "") -> dict[str, Any]:
        prompt = query or f"Explain finding {finding_id} and suggest remediation."
        return invoke_tool(
            "venruk_workspace",
            {"project_root": str(self._root), "query": prompt},
        )

    def workspace_summary(self) -> dict[str, Any]:
        findings = JetBrainsFindingsClient(self._root).summary()
        scan = invoke_tool("venruk_latest_scan", {"project_root": str(self._root)})
        return {"findings": findings, "latest_scan": scan}
