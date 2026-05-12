# VS Code Golden Path (MRP-02 / P3-S1)

**Finding:** P3-G3-02, P3-G3-05, P9-G9-01  
**Extension:** `packages/venruk-vscode/`

## Prerequisites

- Python 3.12+ with Venruk installed (`uv pip install -e ".[dev]"`)
- VS Code 1.85+
- Open workspace folder containing scanned project

## Install extension (development)

```bash
cd packages/venruk-vscode
npm install
npm run compile
```

In VS Code: **Run and Debug → Launch Extension** (F5).

## Golden path workflow

1. Open a Python project in VS Code.
2. Run `venruk scan .` in terminal (creates Intelligence Store).
3. Command palette → **Venruk: Reachability Summary** — shows MCP-backed summary.
4. **Venruk: Open Dashboard** — loads engineering dashboard via MCP.
5. **Venruk: Explain Finding** — enter finding ID from scan output.

## Architecture

Extension invokes MCP tools via embedded Python (`invoke_tool`), not direct scanner calls. Production surfaces route through `WorkspaceService` (ADR-012).

## Known limitations (MRP-02)

- `spawnSync` used for MCP bridge (async migration = IR S8 / MRP-11).
- Requires Venruk on PATH and project `src/` for dev-mode MCP script path.

## Qualification smoke test

```bash
pytest tests/integration/devex/test_vscode_extension_smoke.py -v
```

## Evidence

Store run logs under `docs/platform_qualification/PQP-3/evidence/vscode/`.
