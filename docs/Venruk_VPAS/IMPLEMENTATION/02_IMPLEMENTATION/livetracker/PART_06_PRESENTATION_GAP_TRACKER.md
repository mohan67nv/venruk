# Part 06 — Presentation Platform Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 5**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze)

---

## Rollup snapshot (post Sprint 5)

| Metric | Value |
|--------|-------|
| Registry count (Sprint 5 scope) | 8 (ENG-0400, 0405–0407, 0409, 0412, 0414 + wire 0305/0310) |
| ✅ Implemented | **5** (0401–0403, 0408, 0410–0411, 0413 — pre-existing) |
| 🟡 Partial | **8** (in-scope Sprint 5 capabilities) |
| ⬜ Missing | **4** (0404, 0415–0417 — deferred Gen6+) |
| **Canonical layer %** | **50%** (8/8 🟡 in Sprint 5 scope) |
| Sprint 5 milestone label | ~85% (coordinator + v1 wire + SSE + UI actions) |
| Tests (Sprint 5 gate) | `test_sprint5_presentation_platform_green.py` — 9/9 PASS |

**Excluded from Sprint 5:** ENG-0404 Widget SDK, ENG-0415–0417 (Sprint 10+).

---

## Sprint changelog (Part 06 only)

| Sprint | Date | Part 06 impact |
|--------|------|----------------|
| **0–4** | 2026-07-05 | Strong assets: dashboard, CLI, MCP, SARIF; backend v1 routes without React wire |
| **5** | 2026-07-05 | PresentationCoordinator, v1 view route, frontend wire, SSE, search UI, decision actions, PDF export |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Sprint 5 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0400 | Presentation Coordinator | 🟡 | `presentation/coordinator.py` | Formal facade; layout overlay; Platform Core `present()` | All prod render via coordinator | 8 |
| ENG-0405 | Rendering Engine | 🟡 | `dashboard/web/` | v1 view fetch + SSE invalidation | Full 2031 mode registry in shell | 8 |
| ENG-0406 | Export Engine | 🟡 | `reports/generator.py` | v1 PDF export route | Multi-format v1 export matrix | 8 |
| ENG-0407 | REST API | 🟡 | `dashboard/v1_routes.py` | `GET /v1/api/workspace/view/{kind}` + frontend wire | Full v1 parity checklist | 8 |
| ENG-0409 | IDE Integration | 🟡 | `integrations/jetbrains/` | Decision widget IDE routing unchanged | JetBrains plugin completion | 10+ |
| ENG-0412 | GitHub PR Renderer | 🟡 | `copilot/integrations/` | No change — pre-existing partial | Full PR comment renderer v2 | 8 |
| ENG-0414 | HTML/PDF Renderer | 🟡 | `reports/scan_report_renderer.py` | v1 PDF export baseline | Rich PDF layout engine | 8 |
| ENG-0305 | Adaptive Composition (wire) | 🟡 | cross-layer | Frontend tier headers + v1 views | Full adaptive mode shell | 8 |
| ENG-0310 | Experience Search (wire) | 🟡 | cross-layer | ⌘K search via v1 API | Semantic + Sourcegraph | 8 |

---

## Cross-cutting concerns

| Concern | Status after Sprint 5 | Gap to ✅ | Close sprint |
|---------|----------------------|-----------|--------------|
| G-P0-06 2031 frontend wire | **Closed** — React uses `/v1/api/workspace/view/*` | 2031-only modes in sidebar | 8 |
| G-P0-07 SSE consumer | **Closed** — `useWorkspaceSse` in shell | Patch-driven widget refresh | 8 |
| G-P1-03 Presentation Coordinator | **Closed** — coordinator live | Production-only path enforcement | 8 |
| G-P1-12 Decision actions UI | **Closed** — widget calls v1 API | Assign/dismiss actions | 8 |
| V-03 contract mismatch | **Closed** | Contract plane schema validation | 8 |

---

## Sprint 5 evidence

| Deliverable | Path | Test |
|-------------|------|------|
| PresentationCoordinator | `presentation/coordinator.py` | `test_eng_0400_presentation_coordinator_renders_view` |
| v1 view route | `dashboard/v1_routes.py` | `test_v1_workspace_view_route` |
| PDF export | `v1_routes.py` export route | `test_v1_pdf_export_route` |
| Frontend v1 wire | `bff-fetch.ts`, `view-routes.ts` | `test_frontend_v1_view_routes_wired` |
| SSE hook | `useWorkspaceSse.ts`, `WorkspaceShell.tsx` | `test_frontend_sse_hook_exists` |
| Decision actions UI | `DecisionQueueWidget.tsx`, `v1-api.ts` | `test_frontend_decision_action_client_wired` |
| Experience search UI | `CommandPalette.tsx` | `test_command_palette_experience_search_wired` |
| Platform Core seam | `core_coordinator.present()` | `test_platform_core_present_delegates` |

---

## MVP freeze sign-off (pre-Sprint 9)

- [x] In-scope ENG-0400/0405/0406/0407/0409/0412/0414 bound (`test_part06_presentation_mvp_green.py`)
- [x] Coordinator-only render seam via `core.present()`; adaptive + static both green
- [x] ENG-0404 / 0415 / 0416 / 0417 deferred → **ADR-025** (Gen6–Gen8)
- **Sign-off:** `part-06-presentation-mvp-2026-07-05` — owner: Architecture Board

**Next planned work:** Sprint 9 — Product Capabilities.
