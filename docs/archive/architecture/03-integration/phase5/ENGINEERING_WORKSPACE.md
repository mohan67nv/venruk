# Engineering Workspace

**Wave:** Phase 5 Wave B (P5-6 + P5-7 + P5-8)  
**Module:** `venruk.workspace`  
**Status:** Frozen (phase5-waveb-v1.0.0)

---

## Purpose

`EngineeringWorkspace` is an **aggregation layer** for presentation surfaces. It never performs scanning, reasoning, governance, learning, or AI.

```
EngineeringWorkspace
├── Review
├── Findings
├── Policies / Recommendations
├── Health
├── Portfolio
├── Fleet
├── Learning
├── Copilot Context
├── Dashboard Models
├── Runtime Status
└── Repository Summary
```

---

## Public API

```python
from venruk.workspace import (
    create_workspace,
    create_workspace_from_run,
    render_dashboard_view,
    render_ide_view,
    export_workspace_json,
    DashboardKind,
    IDEClient,
)
```

| Function | Description |
|---|---|
| `create_workspace(root)` | Build workspace via composed pipeline |
| `create_workspace_from_run(result)` | Build from `IntelligenceRunResult` |
| `render_dashboard_view(ws, kind)` | Executive / Engineering / Security / Platform / Fleet / Repository |
| `render_ide_view(ws, client)` | VS Code, JetBrains, Cursor, REST, CLI |

---

## Architecture rules

1. Dashboards consume **Workspace only** — never Scanner directly.
2. IDEs consume **Review objects** via existing renderers.
3. Trust metadata propagates on every workspace snapshot.

---

*Phase 5 Wave B — Engineering Workspace*
