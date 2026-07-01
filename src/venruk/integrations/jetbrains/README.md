# Venruk JetBrains Plugin (beta)

MVP client lives in `src/venruk/integrations/jetbrains/client.py`.

## Install (beta)

1. Build the Kotlin plugin from `packages/venruk-jetbrains/` (IntelliJ Platform SDK).
2. Point the plugin at a local Venruk workspace root.
3. The plugin calls `JetBrainsFindingsClient.summary()` to render findings in the IDE tool window.

## Parity (VS Code vs JetBrains)

| Feature | VS Code | JetBrains (beta) |
|---|---|---|
| Show findings | ✅ | ✅ |
| Explain via MCP | ✅ | 🔜 |
| Workspace build | ✅ | 🔜 |
| Fleet view | ✅ | — |

Status: **beta** — findings display only; MCP wiring follows in MRP-11.
