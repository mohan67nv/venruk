# Sprint P-03 — Engineering Workspace — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-15  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Master plan:** [§ P-03](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-03--engineering-workspace)  
**P-02 exit:** [P-02/SPRINT_EXIT.md](../P-02/SPRINT_EXIT.md)

---

## Sprint goal

Complete the **Engineering Workspace** — repository intelligence, security, architecture, quality, and PR review surfaces so engineers can answer *"what needs attention?"* without the CLI.

## Deliverables

| ID | Deliverable | Status | Evidence |
|----|-------------|--------|----------|
| E-01 | Scan progress SSE UI | ✅ | `useScanEvents.ts`, `ScanProgressPanel.tsx`, `Header.tsx` |
| E-02 | Engineering sub-navigation | ✅ | `EngineeringSubNav.tsx` |
| E-03 | PR review panel (copilot) | ✅ | `PrReviewPanel.tsx`, `/v1/api/product/copilot/*` |
| E-04 | Export triggers (PDF/HTML/SARIF) | ✅ | `workspace-exports.ts`, `workspace_routes.py` |
| E-05 | Repository selector | ✅ | `RepositorySelector.tsx`, `/api/workspace/repos` |
| E-06 | Finding detail drawer | ✅ | `FindingDetailDrawer.tsx`, `FindingDetailProvider` |
| E-07 | Engineering integration smoke | ✅ | `test_engineering_workspace_smoke.py` |
| E-08 | Batch A VDS spot-check | ✅ | `BATCH_A_VDS_SPOTCHECK.md` |
| E-09 | Virtualized widget grid | ✅ | `VirtualizedWidgetGrid.tsx` |
| E-10 | Finding drawer → Decision Queue | ✅ | `DecisionQueueWidget.tsx` Details button |
| E-11 | Fleet-aware repo switching | ✅ | `workspace-repo-context.tsx`, `project_root` BFF param |
| E-12 | Playwright E2E + scan tests | ✅ | `e2e/engineering-dashboard.spec.ts`, scan populate test |
| E-13 | Clean URL static serve | ✅ | `face_static.py` → `/engineering` |
| E-14 | Widget tier permission guards | ✅ | `widget-permissions.ts`, `DashboardShell.tsx` |
| E-15 | 1024px responsive layout | ✅ | `globals.css` `@media (max-width: 1024px)` + E2E viewport test |

## Master plan acceptance criteria

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Day-One: first scan with visible progress | ✅ | [DAY_ONE_SCAN_UX.md](./DAY_ONE_SCAN_UX.md), `test_engineering_scan_sse_lifecycle.py` |
| Security/architecture widgets show real store data | ✅ | `test_security_view_returns_widgets`, Batch A projections |
| PR review copilot answer with citations | ✅ | `PrReviewPanel.tsx`, `test_copilot_explain_returns_answer_with_citations` |
| No lorem ipsum / demo data in production mode | ✅ | `BATCH_A_VDS_SPOTCHECK.md` |
| Export produces downloadable artifact | ✅ | `test_export_pdf_format`, HTML/SARIF routes |
| Responsive ≥1280px and usable at 1024px | ✅ | `globals.css` breakpoints, E2E 1024px test |
| Widget permission guards enforced | ✅ | `widget-permissions.ts`, `test_widget_permissions_green.py` |

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_engineering_workspace_smoke.py -q
uv run pytest tests/integration/devex/test_engineering_scan_populates_view.py -q
uv run pytest tests/integration/devex/test_engineering_scan_sse_lifecycle.py -q
uv run pytest tests/unit/face/test_widget_permissions_green.py -q
make face-e2e
```

Manual: `/engineering` → Scan now → progress panel → widgets refresh; PR Review tab → copilot citations; community tier hides fleet widgets.

## Deferred to P-04+

- Batch BC/D widget polish (StatGrid scaffolds remain)
- Execution / knowledge workspace depth
- SAML enterprise admin
- Widget load P95 < 500ms perf gate (warm-store benchmark → P-06)
- Repository timeline passport depth (P-05)

---

END
