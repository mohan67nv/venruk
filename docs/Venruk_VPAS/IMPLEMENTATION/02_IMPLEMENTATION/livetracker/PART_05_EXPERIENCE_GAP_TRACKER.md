# Part 05 — Engineering Experience Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 4**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze)

---

## Rollup snapshot (post Sprint 4)

| Metric | Value |
|--------|-------|
| Registry count (Sprint 4 scope) | 11 (ENG-0300…0310) |
| ✅ Implemented | **0** |
| 🟡 Partial | **11** |
| ⬜ Missing | **0** (in scope) |
| **Canonical layer %** | **50%** |
| Sprint 4 milestone label | ~80% (coordinator + layout + APIs delivered) |
| Tests (Sprint 4 gate) | `test_sprint4_engineering_experience_green.py` — 8/8 PASS |

**Excluded from Sprint 4:** ENG-0311 Experience Analytics (Gen6 — Sprint 10+).

---

## Sprint changelog (Part 05 only)

| Sprint | Date | Part 05 impact |
|--------|------|----------------|
| **0–3** | 2026-07-05 | Y33 partial: intent, personalization, adaptive composition hooks |
| **4** | 2026-07-05 | ExperienceCoordinator, Layout Engine, context/navigation/search/decision APIs, session memory |
| **5** | 2026-07-05 | Presentation wire — React → `/v1/api/*`, SSE, UI decision actions |

---

## Per-capability tracker (Sprint 5 wire items)

| ENG ID | Capability | Status | Sprint 5 delta |
|--------|------------|--------|----------------|
| ENG-0305 | Adaptive Composition | 🟡 | Frontend v1 view wire + tier headers — **wired Sprint 5** |
| ENG-0309 | Workspace Navigation | 🟡 | Shell uses v1-backed views — partial wire |
| ENG-0310 | Experience Search | 🟡 | ⌘K palette → `/v1/api/workspace/search` — **wired Sprint 5** |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Sprint 4 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0300 | Experience Coordinator | 🟡 | `experience/coordinator.py` | `compose()` canonical entry; Platform Core seam | All prod compose via coordinator | 8 |
| ENG-0301 | Context Engine | 🟡 | `experience/context_engine.py` | Workspace + intelligence + reasoning context | Full VPAS context slots; copilot parity | 8 |
| ENG-0302 | Intent Engine | 🟡 | `platform/intent.py` | Integrated in coordinator compose | LLM intent (Gen6); reasoning hints | 8 |
| ENG-0303 | Experience Engine | 🟡 | `platform/composition.py` | Intent boost + personalization in coordinator | VPAS experience engine contract complete | 8 |
| ENG-0304 | Personalization Engine | 🟡 | `platform/personalization.py` | Wired in coordinator | Cross-device profile store | 8 |
| ENG-0305 | Adaptive Composition | 🟡 | `platform/composition.py`, `tier_gate.py` | Full compose via coordinator + decision queue | Frontend wire Sprint 5 | 5 + 8 |
| ENG-0306 | Layout Engine | 🟡 | `experience/layout_engine.py` | Tier × intent zones; ProjectionBuilder helper | Custom layouts; drag-drop specs | 8 |
| ENG-0307 | Notification Engine | 🟡 | `dashboard/notify_routes.py`, `platform/notifications.py` | Existing routes; v1 contracts deferred | Unified v1 notification BFF | 8 |
| ENG-0308 | Workspace Memory | 🟡 | `experience/workspace_memory.py` | Session continuity JSONL | Full workspace state + memory intel merge | 8 |
| ENG-0309 | Workspace Navigation | 🟡 | `experience/navigation.py` | Modes + deep links API | Shell wire Sprint 5 | 5 + 8 |
| ENG-0310 | Experience Search | 🟡 | `experience/search.py` | `GET /v1/api/workspace/search` | Sourcegraph + semantic search | 5 + 8 |

---

## Cross-cutting concerns

| Concern | Status after Sprint 4 | Gap to ✅ | Close sprint |
|---------|----------------------|-----------|--------------|
| G-P1-02 Experience Coordinator missing | **Closed** — coordinator live | Production paths only | 5 |
| G-P1-12 Decision actions local-only UI | **Closed** — UI calls v1 decision API | Assign/dismiss actions | 8 |
| Layout → Projection Builder | **Closed Sprint 5** — PresentationCoordinator applies layout | All views layout-aware in adaptive tier | 8 |

---

## Sprint 5 evidence (cross-layer wire)

| Deliverable | Path |
|-------------|------|
| v1 view fetch | `dashboard/web/src/lib/bff-fetch.ts` |
| SSE consumer | `dashboard/web/src/lib/hooks/useWorkspaceSse.ts` |
| Decision action UI | `DecisionQueueWidget.tsx` |

---

## Sprint 4 evidence

| Deliverable | Path | Test |
|-------------|------|------|
| ExperienceCoordinator | `experience/coordinator.py` | `test_eng_0300_coordinator_compose_produces_layout_and_widgets` |
| Layout Engine | `experience/layout_engine.py` | `test_eng_0306_layout_engine_zones` |
| Session memory | `experience/workspace_memory.py` | `test_eng_0308_workspace_session_persists` |
| Navigation | `experience/navigation.py` | `test_eng_0309_navigation_and_deep_link` |
| Search API | `experience/search.py`, `v1_routes.py` | `test_eng_0310_experience_search` |
| Decision actions | `experience/decision_actions.py` | `test_decision_action_api_records_memory` |
| Platform Core seam | `core_coordinator.compose_experience()` | `test_platform_core_compose_experience_delegates` |

---

## MVP freeze sign-off (pre-Sprint 9)

- [x] ENG-0300…0310 bound to real modules (`test_part05_experience_mvp_green.py`)
- [x] Adaptive compose uses public `compose_personalized` API (private `_experience` access removed)
- [x] ENG-0311 Experience Analytics deferred → **ADR-025** Gen6
- **Sign-off:** `part-05-experience-mvp-2026-07-05` — owner: Architecture Board

**Next planned work:** Sprint 9 — Product Capabilities.
