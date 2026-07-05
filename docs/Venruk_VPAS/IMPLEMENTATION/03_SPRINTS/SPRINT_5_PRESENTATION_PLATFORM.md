# Sprint 5 — Presentation Platform

**Status:** ✅ COMPLETE  
**Date:** 2026-07-05  
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 5  
**Gap Tracker:** `livetracker/PART_06_PRESENTATION_GAP_TRACKER.md`  
**Next Sprint:** Sprint 6 — Engineering Operating System

---

## Sprint Goal

Wire the 2031 frontend to `/v1/api/*`, consume SSE for continuous intelligence,
and complete Presentation coordinator and API parity — delivering the full
Face experience end-to-end.

---

## Deliverables

| # | Deliverable | Implementation | Status |
|---|-------------|----------------|--------|
| 1 | ENG-0400 Presentation Coordinator | `presentation/coordinator.py` | ✅ |
| 2 | ENG-0407 v1 view route | `GET /v1/api/workspace/view/{kind}` | ✅ |
| 3 | Frontend v1 wire | `bff-fetch.ts`, `view-routes.ts`, `v1-api.ts` | ✅ |
| 4 | SSE consumer (G-P0-07) | `useWorkspaceSse.ts` + `WorkspaceShell` | ✅ |
| 5 | Experience Search UI (ENG-0310) | `CommandPalette` → `/v1/api/workspace/search` | ✅ |
| 6 | Decision action UI (G-P1-12) | `DecisionQueueWidget` → decision API | ✅ |
| 7 | ENG-0414 PDF export baseline | `GET /v1/api/workspace/report/export` | ✅ |
| 8 | Platform Core seam | `core_coordinator.present()` | ✅ |
| 9 | Architecture tests | `test_sprint5_presentation_platform_green.py` | ✅ 9/9 |

---

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| `view-routes.ts` uses `/v1/api/*` for workspace views | ✅ |
| Web shell subscribes to SSE patch stream | ✅ |
| `test_2031_architecture_green.py` extended (v1 view parity) | ✅ |
| `test_layer_imports_green.py` remains PASS | ✅ |
| `test_face_s10_green.py` extended for v1 wire evidence | ✅ |
| G-P0-06 and G-P0-07 closed (partial → wired) | ✅ |
| V-03 dependency violation closed | ✅ |

---

## Layer Coverage Impact

| Layer | Before | After |
|-------|--------|-------|
| Part 06 Presentation Platform | ~68% | **~85%** milestone (canonical 50% 🟡 in scope) |

---

## Gaps Closed (Partial → Wired)

| Gap | Status |
|-----|--------|
| G-P0-06 2031 frontend wire | ✅ React → `/v1/api/workspace/view/*` |
| G-P0-07 SSE consumer | ✅ `useWorkspaceSse` in shell |
| G-P1-03 Presentation Coordinator | ✅ `presentation/coordinator.py` |
| G-P1-12 Decision actions local-only UI | ✅ Widget calls v1 decision API |
| V-03 Experience/Presentation contract mismatch | ✅ Closed |
