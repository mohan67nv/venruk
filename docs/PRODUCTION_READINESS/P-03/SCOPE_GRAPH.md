# P-03 Scope Graph — read this first

**Sprint:** Engineering Workspace  
**Updated:** 2026-07-15  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing.

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| Platform shell | `WorkspaceShell.tsx`, `/engineering` route | P-02 complete |
| Dashboard projection | `DashboardShell.tsx` → `GET /v1/api/workspace/view/engineering` | Real Batch A widgets |
| Batch A engineering (11) | `widgets/batch-a/*` | Real — hero + body grid |
| Batch A security (8) | `widgets/batch-a/*` | Real — security face mode |
| Batch BC/D | `batch-bc/`, `batch-d/` | Generic StatGrid scaffolds |
| Scan enqueue + SSE UI | `ScanProgressPanel.tsx`, `useScanEvents.ts` | P-03 Wave 1 |
| Copilot + PR panel | `PrReviewPanel.tsx`, `/api/workspace/copilot` | P-03 Wave 1 |
| Export BFF | PDF/HTML/SARIF via `workspace-exports.ts` | P-03 Wave 1 |
| Finding drawer | `FindingDetailDrawer.tsx` + `FindingDetailProvider` | P-03 Wave 2 |
| Fleet repo switching | `/api/workspace/repos`, `workspace-repo-context.tsx` | P-03 Wave 2 |
| Widget virtualization | `VirtualizedWidgetGrid.tsx` | P-03 Wave 2 |
| Widget tier guards | `widget-permissions.ts` | P-03 exit |
| Clean URL static serve | `face_static.py` → `/engineering` | P-03 Wave 2 |
| VDS empty/error | `EmptyState`, `ErrorState`, `Skeleton` | Used in `DashboardShell` |

---

## P-03 Wave 1 (complete)

| ID | Deliverable | Path | Depends |
|----|-------------|------|---------|
| E-01 | Scan progress SSE UI | `useScanEvents.ts`, `ScanProgressPanel.tsx`, `Header.tsx` | — |
| E-02 | Engineering sub-navigation | `EngineeringSubNav.tsx`, `WorkspaceShell.tsx` | — |
| E-03 | PR review panel (copilot) | `PrReviewPanel.tsx`, `v1-api.ts` | E-02 |
| E-04 | Export triggers (PDF/HTML/SARIF) | `workspace-exports.ts`, `workspace_routes.py`, palette | — |
| E-05 | Repository selector | `RepositorySelector.tsx`, `Header.tsx` | — |
| E-06 | Finding detail drawer | `FindingDetailDrawer.tsx` | — |
| E-07 | Engineering integration smoke | `test_engineering_workspace_smoke.py` | E-01…E-04 |

---

## P-03 Wave 2 (complete)

| ID | Deliverable | Notes |
|----|-------------|-------|
| E-08 | Widget VDS spot-check | ✅ `BATCH_A_VDS_SPOTCHECK.md` |
| E-09 | Virtualized widget grid | ✅ `VirtualizedWidgetGrid.tsx` |
| E-10 | Finding drawer wiring | ✅ `FindingDetailProvider` + Decision Queue |
| E-11 | Fleet repo switching | ✅ `/api/workspace/repos` + context |
| E-12 | Playwright E2E + scan test | ✅ `e2e/engineering-dashboard.spec.ts` |

---

## Explicitly out of scope (P-04+)

- Execution workspace depth (P-04)
- Knowledge workspace pages (P-05)
- Batch BC/D widget polish (unless Day-One blocker)
- SAML / enterprise admin

---

## Read order for agents

1. This file
2. `P-03/README.md`
3. `DashboardShell.tsx` + `widgets/batch-a/EngineeringHeroLayout.tsx`
4. Only the component you are editing
5. Master plan § P-03 for acceptance criteria

---

END
