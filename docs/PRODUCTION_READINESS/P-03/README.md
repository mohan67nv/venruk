# Sprint P-03 — Engineering Workspace

**Status:** **COMPLETE** ✅ (exit 2026-07-15)  
**Exit record:** [SPRINT_EXIT.md](./SPRINT_EXIT.md)  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md) — read this first  
**Master plan:** [§ P-03](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-03--engineering-workspace)  
**P-02 exit:** [P-02/SPRINT_EXIT.md](../P-02/SPRINT_EXIT.md)  
**Live status:** [01_LIVE_EXECUTION_STATUS.md](../01_LIVE_EXECUTION_STATUS.md)

---

## Sprint goal

Complete the **Engineering Workspace** — repository intelligence, security, architecture, quality, and PR review surfaces so engineers can answer *"what needs attention?"* without the CLI.

## Wave 2 — complete

| ID | Deliverable | Status |
|----|-------------|--------|
| E-08 | Batch A VDS spot-check | ✅ Done |
| E-09 | Virtualized widget grid | ✅ Done |
| E-10 | Finding drawer → Decision Queue | ✅ Done |
| E-11 | Fleet-aware repo switching | ✅ Done |
| E-12 | Playwright E2E + scan populate test | ✅ Done |

## Wave 1 — complete

| ID | Deliverable | Status |
|----|-------------|--------|
| E-01 | Scan progress SSE UI | ✅ Done |
| E-02 | Engineering sub-navigation | ✅ Done |
| E-03 | PR review panel (copilot) | ✅ Done |
| E-04 | Export triggers (PDF/HTML/SARIF) | ✅ Done |
| E-05 | Repository selector | ✅ Done |
| E-06 | Finding detail drawer | ✅ Done (wired via `FindingDetailProvider`) |
| E-07 | Engineering integration smoke | ✅ Done |

## Key paths

- Shell: `src/venruk/dashboard/web/src/components/WorkspaceShell.tsx`
- Engineering view: `src/venruk/dashboard/web/src/components/DashboardShell.tsx`
- Batch A widgets: `src/venruk/dashboard/web/src/components/widgets/batch-a/`
- BFF views: `src/venruk/dashboard/routes/workspace_routes.py`
- Scan SSE: `src/venruk/dashboard/realtime.py`
- Projections: `src/venruk/projections/batch_a.py`

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_engineering_workspace_smoke.py -q
uv run pytest tests/integration/devex/test_engineering_scan_populates_view.py -q
uv run pytest tests/unit/face/test_batch_a_widgets_green.py -q
uv run pytest tests/integration/devex/test_engineering_scan_sse_lifecycle.py -q
uv run pytest tests/unit/face/test_widget_permissions_green.py -q
make face-e2e   # Playwright against venruk dashboard :8010
```

---

END
