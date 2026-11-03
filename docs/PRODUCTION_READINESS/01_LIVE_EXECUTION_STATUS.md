# Venruk Live Execution Status

**Program:** Production Readiness → GA  
**Master plan:** [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md)  
**Sprint index:** [README.md](./README.md) · [P-00/](./P-00/) · … · [P-05/](./P-05/) · [P-06/](./P-06/) · [P-07/](./P-07/) · [P-08/](./P-08/)  
**Intelligence plan:** [FINAL_VENRUK_INTELLIGENCE.md](./FINAL_VENRUK_INTELLIGENCE.md) (**APPROVED** 2026-07-21) · [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md)  
**Last updated:** 2026-07-17  
**Owner:** Lead Staff Engineer / Platform Engineering

> Update this file at **every sprint exit** and on **material blocker changes**.

---

## Current sprint

| Field | Value |
|-------|-------|
| **Sprint** | **P-05 — Knowledge Workspace** |
| **Status** | **IN PROGRESS** (Wave 1 ✅ 2026-07-18; Wave 2 ✅ 2026-07-20; Wave 3 started 2026-07-21 — K-10/K-11) |
| **Started** | 2026-07-17 |
| **Sprint goal** | Knowledge + org surfaces, face modes, onboarding, **G-25** diagram lenses |
| **Scope** | [Master plan § P-05](./99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-05--knowledge-workspace) · [P-05/SCOPE_GRAPH.md](./P-05/SCOPE_GRAPH.md) |
| **Mock index** | [FRONTEND/MOCK_REGISTRY_MAP.md](./FRONTEND/MOCK_REGISTRY_MAP.md) |
| **P-04 exit** | [P-04/SPRINT_EXIT.md](./P-04/SPRINT_EXIT.md) |

---

## Live phase dashboard

**GA goal:** **100%** on every track at **P-10 General Availability** — sole roadmap until GA: [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md).

**Snapshot:** post **P-04 exit** (2026-07-17). Update this table at every sprint exit.

### Track summary (now → GA)

| Track | Program / scope | Start (pre-P-00) | **Now** (P-04 ✅) | **GA @ P-10** | Primary closing sprints |
|-------|-----------------|-----------------:|------------------:|--------------:|-------------------------|
| **Frontend** | [01_FRONTEND_PROGRAM.md](./01_FRONTEND_PROGRAM.md) · MOCK_REGISTRY M001–M039 | 45% | **88%** | **100%** | P-05, P-08, P-09 |
| **Backend** | [02_BACKEND_PROGRAM.md](./02_BACKEND_PROGRAM.md) · platform runtime depth | 88% | **88%** | **100%** | P-06, P-07, P-08 |
| **Integration** | FE ↔ BFF ↔ API · E2E · OIDC · smokes · PR/PV hooks | ~40% | **72%** | **100%** | P-02–P-05, P-08, P-10 |
| **Launch** | [05_LAUNCH_PROGRAM.md](./05_LAUNCH_PROGRAM.md) · polish · packaging · GA gate | 35% | **38%** | **100%** | P-09, P-10 |
| **Overall readiness** | Honest production readiness (master plan) | 65–70% | **84%** | **100%** | P-00 … P-10 |

*Integration % = cross-layer wiring evidence (Playwright E2E, integration smokes, BFF routes live, auth path, execution bridge) — not a separate program doc.*

### Sprint phase ledger

Cumulative **target** percentages per track at each phase exit. **Bold** = measured/accepted at last closed sprint.

| Phase | Sprint | Status | Frontend | Backend | Integration | Launch | Overall |
|------:|--------|--------|----------:|---------:|-------------:|-------:|--------:|
| 0 | P-00 Repository alignment | ✅ Complete | 45% | 88% | 45% | 38% | 67% |
| 1 | P-01 Design system | ✅ Complete | 52% | 88% | 48% | 38% | 69% |
| 2 | P-02 Platform shell | ✅ Complete | 65% | 88% | 58% | 38% | 74% |
| 3 | P-03 Engineering workspace | ✅ Complete | 78% | 88% | 66% | 38% | 79% |
| 4 | P-04 Execution workspace | ✅ Complete | **88%** | **88%** | **72%** | **38%** | **84%** |
| 5 | P-05 Knowledge workspace | ◻ **In progress** | 92% | 88% | 78% | 40% | 86% |
| 6 | P-06 Backend hardening | ◻ Planned | 88% | 94% | 82% | 42% | 88% |
| 7 | P-07 Cloud platform | ◻ Planned | 88% | 96% | 86% | 50% | 90% |
| 8 | P-08 Enterprise operations | ◻ Planned | 95% | 98% | 92% | 65% | 94% |
| 9 | P-09 Launch readiness | ◻ Planned | 98% | 99% | 96% | 85% | 97% |
| 10 | P-10 **General Availability** | ◻ Planned | **100%** | **100%** | **100%** | **100%** | **100%** |

**P-04 integration evidence (72%):** `test_platform_shell_smoke.py`, `test_engineering_*`, `test_execution_workspace_smoke.py`, Playwright E2E (engineering + execution), OIDC stub, Engineering → Execution bridge, notifications `/api/workspace/notifications`.

**P-05 integration evidence (target 78%):** `test_organization_knowledge_smoke.py` (14 tests — org/knowledge BFF chain, Face routes, static export artifacts), `test_customer_segment_green.py`, Option C sidebar in production shell.

---

## Completed work

### Sprint P-04 — COMPLETE ✅

| # | Deliverable | Evidence |
|---|-------------|----------|
| 1 | Execution workspace panel | `ExecutionWorkspacePanel.tsx` |
| 2 | Remediation queue + fix cards | `ExecutionQueuePanel.tsx`, `FixSuggestionCard.tsx` |
| 3 | Approve / reject / defer | Remediation BFF + queue actions |
| 4 | Execution timeline (W2) | `ExecutionTimelinePanel.tsx` |
| 5 | Validation panel (W2) | `ExecutionValidationPanel.tsx` |
| 6 | Job SSE + poll fallback (W2) | `useExecutionJobEvents.ts`, `realtime.py` |
| 7 | Fix agent BFF parity (W2) | `product_routes.py` |
| 8 | Engineering → execution bridge (W2) | `DecisionQueueWidget.tsx` Fix now |
| 9 | Integration smoke | `test_execution_workspace_smoke.py` |
| 10 | Playwright E2E (W2) | `e2e/execution-workspace.spec.ts` |
| 11 | Sprint exit record | [P-04/SPRINT_EXIT.md](./P-04/SPRINT_EXIT.md) |
| 12 | Official mock index (M001–M039) | [FRONTEND/MOCK_REGISTRY_MAP.md](./FRONTEND/MOCK_REGISTRY_MAP.md) |

### Sprint P-03 — COMPLETE ✅

| # | Deliverable | Evidence |
|---|-------------|----------|
| 1 | Scan progress SSE UI | `useScanEvents.ts`, `ScanProgressPanel.tsx`, [DAY_ONE_SCAN_UX.md](./P-03/DAY_ONE_SCAN_UX.md) |
| 2 | Engineering sub-nav + PR review | `EngineeringSubNav.tsx`, `PrReviewPanel.tsx` |
| 3 | Export PDF/HTML/SARIF | `workspace_routes.py`, integration smoke |
| 4 | Repository selector + fleet repos | `RepositorySelector.tsx`, `/api/workspace/repos` |
| 5 | Finding detail drawer | `FindingDetailProvider`, Decision Queue wiring |
| 6 | Virtualized widget grid | `VirtualizedWidgetGrid.tsx` |
| 7 | Widget tier permission guards | `widget-permissions.ts` |
| 8 | 1024px responsive layout | `globals.css`, E2E viewport test |
| 9 | Clean URL static serve | `face_static.py` |
| 10 | Playwright E2E (4 tests) | `e2e/engineering-dashboard.spec.ts` |
| 11 | Integration + unit smoke | `test_engineering_*`, `test_widget_permissions_green.py` |
| 12 | Sprint exit record | [P-03/SPRINT_EXIT.md](./P-03/SPRINT_EXIT.md) |

### Sprint P-02 — COMPLETE ✅

| # | Deliverable | Evidence |
|---|-------------|----------|
| 1 | Platform routes (6 paths) | `workspace-platform-routes.ts`, `app/*/page.tsx` |
| 2 | Auth provider + login | `workspace-auth.tsx`, `app/login/page.tsx` |
| 3 | Org switcher + breadcrumbs | `OrgSwitcher.tsx`, `WorkspaceBreadcrumbs.tsx` |
| 4 | Command palette ≥15 + search | `CommandPalette.tsx`, `GlobalSearchBar.tsx` |
| 5 | Notifications feed panel | `NotificationsPanel.tsx`, `useNotifications.ts` |
| 6 | OIDC staging redirect | `sso_routes.py`, `login/callback` |
| 7 | Integration smoke tests | `test_platform_shell_smoke.py` |
| 8 | Static build (12 routes) | `make face-build` |
| 9 | Sprint exit record | `P-02/SPRINT_EXIT.md` |

### Sprint P-01 — COMPLETE ✅

| # | Deliverable | Evidence |
|---|-------------|----------|
| 1 | Scope graph | `P-01/SCOPE_GRAPH.md` |
| 2 | Full token set | `vds/tokens/index.ts`, `materials.css` |
| 3 | Primitive library (Button→Tooltip) | `vds/primitives/` |
| 4 | Themes (5) | obsidian-glass, dark, executive-paper, high-contrast, venruk |
| 5 | No-flash theme bootstrap | `app/layout.tsx` + `applyVenrukTheme()` |
| 6 | Motion system | `vds/motion/motion.css` |
| 7 | `/vds-preview` fixture route | `app/vds-preview/page.tsx` |
| 8 | Lucide standard | `lucide-react` |
| 9 | VDS usage guide | `08_DESIGN_SYSTEM.md` |
| 10 | axe WCAG fixtures | `check-face-a11y.mjs` + vds-preview-shell.html |
| 11 | Shell spot-check | `P-01/SHELL_MIGRATION_SPOTCHECK.md` |
| 12 | Static build | `make face-build` → `dashboard/frontend/` |
| 13 | Sprint exit record | `P-01/SPRINT_EXIT.md` |

### Sprint P-00 — COMPLETE ✅

| # | Deliverable | Evidence |
|---|-------------|----------|
| 1 | Master production sprint plan | `99_MASTER_PRODUCTION_SPRINT_PLAN.md` |
| 2 | Live execution tracker | This file |
| 3 | Release gate definition | `P-00/RELEASE_GATE_DEFINITION.md` |
| 4 | Capability audit | `P-00/CAPABILITY_AUDIT.md` |
| 5 | GA packaging policy | `P-00/GA_PACKAGING_POLICY.md` |
| 6 | Sprint P-00 exit record | `P-00/SPRINT_EXIT.md` |
| 7 | Nightly full-suite CI | `.github/workflows/venruk-check-full-nightly.yml` |
| 8 | Makefile `uv run` for all tooling | `Makefile` |
| 9 | Gate expansion (+6 paths, product + CLI) | `scripts/ci/test-gate-paths.txt` (234 lines) |
| 10 | Test fixes (feature flags, L5 env leak) | `test_sprint9_product_foundation_green.py`, `test_learning_phase_l5_green.py` |
| 11 | **`docs/enterprise/sales` compatibility symlink** | Restores RFP/procurement gate paths post-archive |
| 12 | **Full test suite green** | `pytest tests/` — 0 failures |
| 13 | **PR gate green** | `make check` — pass |
| 14 | **Test gate green** | `make test-gate` — 1555 passed |
| 15 | `.cursorignore` — `docs/enterprise/sales/**` | Archive symlink excluded from AI index |

---

## Blockers

| ID | Blocker | Status |
|----|---------|--------|
| ~~B-01~~ | 11 Phase 6 / procurement gate tests | ✅ **Resolved** |
| ~~B-02~~ | RFP scorecard below target | ✅ **Resolved** |
| ~~B-03~~ | Full `pytest tests/` not green | ✅ **Resolved** |
| **B-04** | ~4,541 Ruff issues (full-repo lint) | **Open** — burn-down → P-06 |
| **B-05** | PyPI Alpha classifier | **Open** — policy drafted; change at P-10 |

**No P0 blockers for P-05.**

---

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Nightly `check-full` fails on lint | **Certain** until P-06 | Documented in release gate; tests portion is green |
| Auth complexity in P-02 | Medium | OIDC-only for GA; SAML deferred |
| BFF/API mismatch | Low | Contract tests against `openapi_v1.json` |

---

## Decisions

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-07-18 | **P-05 Wave 1 COMPLETE** | K-01…K-09 shipped; smoke `test_organization_knowledge_smoke.py`; [WAVE1_EXIT](./P-05/WAVE1_EXIT.md) |
| 2026-07-17 | **P-05 IN PROGRESS** | Wave 1: org sub-routes + knowledge shell (K-01…K-09); see [P-05/SCOPE_GRAPH.md](./P-05/SCOPE_GRAPH.md) |
| 2026-07-17 | **P-04 COMPLETE** | Wave 1 + Wave 2 exit; G-17 bridge shipped; M019 full page → P-05 |
| 2026-07-17 | **Mock registry merge** | Claude content layer + repo truth in build script; 39 mocks, schema 2.0.0 |
| 2026-07-17 | **P-05 PLANNED next** | Knowledge, org, face modes, G-25; see [MOCK_REGISTRY_MAP](./FRONTEND/MOCK_REGISTRY_MAP.md) |
| 2026-07-16 | **P-04 IN PROGRESS** | Execution workspace — fix queue, approve gate, timeline |
| 2026-07-15 | **P-03 COMPLETE** | Engineering workspace daily-driver: scan SSE, widgets, E2E, tier guards |
| 2026-07-15 | **P-02 COMPLETE** | Platform shell, notifications, OIDC stub, integration smoke |
| 2026-07-14 | P-00 COMPLETE | All test exit criteria met |
| 2026-07-14 | **P-01 COMPLETE** | VDS foundation + axe fixtures + shell spot-check |
| 2026-07-14 | Venruk brand theme in P-01 | Brand tokens alongside obsidian/executive; layout pass → P-02 |
| 2026-07-14 | Widget migration deferred | P-02…P-05 per scope graph |

---

## % completion by program (detail)

See **[Live phase dashboard](#live-phase-dashboard)** for Frontend / Backend / Integration / Launch tracks and P-00…P-10 phase ledger (GA goal **100%** @ P-10).

| Program | At P-00 start | Now (P-04) | Target (GA @ P-10) |
|---------|-------------:|-----------:|-------------------:|
| **Architecture / VPAS** | 100% | 100% | 100% |
| **Product Strategy** | 100% | 100% | 100% |
| **Production planning** | 100% | 100% | 100% |
| **P-00 Repository alignment** | 0% | **100%** ✅ | 100% |
| **P-01 Design system** | 0% | **100%** ✅ | 100% |
| **Product experience (FE)** | 45% | **88%** | 100% |
| **Platform runtime (BE)** | 88% | 88% | 100% |
| **Cloud platform** | 60% | 60% | 100% |
| **Enterprise operations** | 50% | 50% | 100% |
| **Launch readiness** | 35% | 38% | 100% |
| **Honest production readiness** | 65–70% | **84%** | **100%** |

---

## Next sprint's goals (P-05 — active)

**Sprint P-05 — Knowledge Workspace** (~3 weeks) — **IN PROGRESS** (Wave 2)

1. **Wave 1 ✅ (2026-07-18):** K-01…K-09 complete — org sub-routes, knowledge home, segment hook, Option C sidebar, integration smoke
2. **Wave 2 ✅ (2026-07-20):** G-25 diagram generator + M004 graph lenses — [WAVE2_EXIT](./P-05/WAVE2_EXIT.md)
3. Knowledge drill-downs (M027, M028) — Wave 3 *(not started)*
4. Onboarding M023, notifications page M025, copilot M035 — Wave 3
5. `/findings/:id` full page (M019) — Wave 3

**Tracker:** [P-05/README.md](./P-05/README.md)

**Customer value:** Team shares engineering intelligence and visual architecture with stakeholders.

---

## Sprint history

| Sprint | Status | Exit date | Notes |
|--------|--------|-----------|-------|
| **P-00** | **COMPLETE** ✅ | 2026-07-14 | Repository alignment |
| **P-01** | **COMPLETE** ✅ | 2026-07-14 | VDS foundation |
| **P-02** | **COMPLETE** ✅ | 2026-07-15 | Platform shell, auth, notifications, OIDC stub |
| **P-03** | **COMPLETE** ✅ | 2026-07-15 | Engineering workspace, scan SSE, E2E, tier guards |
| **P-04** | **COMPLETE** ✅ | 2026-07-17 | Execution W1+W2; bridge; E2E; mock registry merge |
| **P-05** | **IN PROGRESS** | 2026-07-17 | Wave 1 ✅ 2026-07-18; Wave 2 ✅ 2026-07-20; Wave 3 pending |
| P-06 … P-10 | Planned | — | See master plan |

---

## Quick links

- [Master sprint plan](./99_MASTER_PRODUCTION_SPRINT_PLAN.md)
- [P-05 scope graph](./P-05/SCOPE_GRAPH.md)
- [P-05 Wave 1 exit](./P-05/WAVE1_EXIT.md)
- [Official mock index (M001–M039)](./FRONTEND/MOCK_REGISTRY_MAP.md)
- [P-04 exit record](./P-04/SPRINT_EXIT.md)
- [P-04 scope graph](./P-04/SCOPE_GRAPH.md)
- [P-03 exit record](./P-03/SPRINT_EXIT.md)
- [P-02 exit record](./P-02/SPRINT_EXIT.md)
- [P-01 exit record](./P-01/SPRINT_EXIT.md)
- [P-00 exit record](./P-00/SPRINT_EXIT.md)
- [Design system guide](./08_DESIGN_SYSTEM.md)
- [Build / gap matrix](./BUILD_STATUS_GAP_MATRIX.md)

---

END
