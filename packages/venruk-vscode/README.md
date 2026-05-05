# Venruk VS Code Extension (Architecture)

Phase 5 Wave C scaffold. Separate package under `packages/venruk-vscode/`.

## Architecture

```
VS Code Extension
    ↓ MCP invoke (venruk_workspace, venruk_search)
Venruk MCP Server
    ↓
EngineeringWorkspace → Review → IDE renderers
```

## Commands

- `venruk.openDashboard` — engineering dashboard view
- `venruk.searchWorkspace` — code search over workspace aggregates
- `venruk.showReview` — review gate summary

## Build

```bash
cd packages/venruk-vscode
npm install
npm run compile
```

## Constraints

- No duplicated intelligence — extension never calls Scanner directly
- Reuses MCP tools and EngineeringWorkspace aggregation layer
