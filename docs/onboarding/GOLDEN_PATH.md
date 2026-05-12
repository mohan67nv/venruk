# VenRuk Golden Path Onboarding (MRP-02 / P9-S0)

Zero-prior-knowledge path: install → scan → IDE → MCP.

## 1. Install

```bash
git clone <repo>
cd codeCTO
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
venruk --version
```

## 2. Initialize project

```bash
cd your-project/
venruk init
venruk config show .
venruk info .
```

## 3. First scan

```bash
venruk scan . --format json --output report.json
venruk review-pr . --strict-reachability
```

## 4. VS Code extension

See [VS Code Golden Path](../devex/VSCODE_GOLDEN_PATH.md).

```bash
cd packages/venruk-vscode
npm install && npm run compile
# Install VSIX or F5 launch from VS Code
```

Commands: `Venruk: Open Dashboard`, `Venruk: Search Workspace`, `Venruk: Explain Finding`.

## 5. MCP (Cursor / Claude Desktop)

```json
{
  "mcpServers": {
    "venruk": {
      "command": "venruk",
      "args": ["mcp", "serve"]
    }
  }
}
```

Tools: `venruk_health`, `venruk_policy_evaluate`, `venruk_explain`, `venruk_impact`.

## 6. Dashboard (developer persona)

```bash
export VENRUK_PROJECT_ROOT=/path/to/your-project
venruk dashboard serve
# Open http://localhost:8000
```

## 7. OSS composition (Wave A preview — full `--with` in MRP-04)

```bash
# When ES4 ships:
venruk scan . --with semgrep,trivy
```

## Next steps

- Competitive benchmarks: `docs/platform_qualification/qualification-lab/`
- Scanner baseline: `docs/enterprise/SCANNER_BASELINE_V1.md`
- WorkspaceService (Phase 6): ADR-012
