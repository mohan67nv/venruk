# IDE + MCP golden path — IR S8 / MRP-11

**Goal:** VS Code and JetBrains developers use the same MCP tool surface.

## VS Code (active)

1. Install Venruk VS Code extension (`packages/venruk-vscode`)
2. Configure MCP server: `venruk mcp serve`
3. Tools: `venruk_latest_scan`, `venruk_policy_evaluate`, `venruk_workspace`, `venruk_fleet_health`

## JetBrains (beta)

1. Install plugin scaffold (`packages/venruk-jetbrains`)
2. Use `JetBrainsMCPBridge` (`integrations/jetbrains/mcp_bridge.py`) for tool parity
3. Findings panel via `JetBrainsFindingsClient`

## Parity matrix

| Capability | VS Code | JetBrains |
|---|---|---|
| Latest scan | ✅ MCP | ✅ client |
| Policy evaluate | ✅ MCP | ✅ MCP bridge |
| Explain finding | ✅ MCP | 🔜 bridge |
| Fleet health | ✅ MCP | — |

Tests: `tests/unit/integrations/test_ide_mcp_mrp11.py`, `tests/unit/integrations/test_mcp_server.py`
