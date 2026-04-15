# IDE Integration

**Wave:** Phase 5 Wave B (P5-7)  
**Module:** `venruk.workspace.ide` + `venruk.integrations.mcp_server`

---

## Supported clients

| Client | Adapter | Output |
|---|---|---|
| VS Code | `IDEClient.VSCODE` | Diagnostics JSON |
| JetBrains | `IDEClient.JETBRAINS` | Diagnostics JSON |
| Cursor | `IDEClient.CURSOR` | Diagnostics JSON (MCP) |
| REST | `IDEClient.REST` | REST envelope |
| CLI | `IDEClient.CLI` | Terminal summary |

---

## Architecture

```
IDE Client
    ↓
render_ide_view(workspace, client)
    ↓
Review object
    ↓
IDERenderer (P5-5)
```

No IDE-specific intelligence. All clients reuse canonical Review objects.

---

## MCP tools

| Tool | Description |
|---|---|
| `venruk_workspace` | Load full EngineeringWorkspace |
| `venruk_workspace_dashboard` | Render dashboard view |

Existing MCP tools (`venruk_latest_scan`, `venruk_fleet_health`) remain complementary.

---

*Phase 5 Wave B — IDE Integration*
