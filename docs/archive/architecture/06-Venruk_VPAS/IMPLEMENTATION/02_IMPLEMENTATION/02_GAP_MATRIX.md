# Gap Matrix — VPAS vs Repository

**Date:** 2026-07-05 (Sprint 11 planned — post Gen8)  
**Verifier:** Cursor  
**Method:** Capability Registry + VPAS Part 04 + repository grep/tests  
**Priority:** P0 (blocks upper layers) · P1 (release-critical) · P2 (Gen5) · P3 (Gen6+) · P4 (Gen10 future)  
**Sprint 11 owner:** `03_SPRINTS/SPRINT_11_PLATFORM_MATURITY.md`

---

## Summary

| Priority | Open Gaps | Description |
|----------|-----------|-------------|
| **P0** | **0** | All closed in Sprints 0–5 (see MVP recheck) |
| **P1** | **0** | All closed in Sprints 1–7 (see MVP recheck) |
| **P2** | 18 | Intelligence subsystems, Experience layout/search, OS command bus | **→ Sprint 11** |
| **P3** | 1 | ENG-0721 Upgrade Manager (Gen6 depth promotion) | **→ Sprint 11** |
| **P4** | 8 | Future Evolution (Part 09) | Gen10 program (post-Sprint 11) |

**Catalog drift (Sprint 11 Phase 11.0):** 7 entries show `missing` in static catalog but
`partial` at runtime — ENG-0700, ENG-0710, ENG-0712, ENG-0714, ENG-0800, ENG-0808, ENG-0812.

**Total missing or incomplete capabilities:** 60 (26 missing + 34 partial-with-gaps)

---

## P0 — Dependency Order (build first)

| # | Gap | Layer | VPAS / ENG ID | Repository State | Blocks | Sprint Owner |
|---|-----|-------|---------------|------------------|--------|--------------|
| G-P0-01 | **Capability Registry runtime** | Platform Core | ENG-0008 | Runtime registry in `platform/eng_capability_registry.py` | All layer coordinators | ✅ **Sprint 1 — partial** (core catalog; extend in Sprint 2+) |
| G-P0-02 | **Contract Plane completeness** | Platform Core | ENG-0007 | `contracts/platform_core.py`, `eng_capability.py`, `workspace_memory.py` | Intelligence, Presentation | ✅ **Sprint 1 — partial** |
| G-P0-03 | **Unified event spine** | Platform Core + OS | ENG-0006, ENG-0713 | `EVENT_SPINE_SPECIFICATION.md` + `platform/event_spine.py` | Experience hooks, fleet materializer | ✅ **Sprint 1** (doc + router) · **Sprint 6** (OS route) |
| G-P0-04 | **Reasoning layer consolidation** | Reasoning | ENG-0206, ENG-0207, ENG-0210 | `reasoning/` canonical package | Experience, Presentation decision queue | ✅ **Sprint 3 — partial** |
| G-P0-05 | **Reasoning Coordinator + Runtime** | Reasoning | ENG-0201, ENG-0213 | `reasoning/coordinator.py` live | Adaptive composition, copilot grounding | ✅ **Sprint 3 — partial** |
| G-P0-06 | **2031 frontend wire** | Experience + Presentation | ENG-0305, ENG-0407 | React wired to `/v1/api/workspace/view/*` | 2031 RC sign-off | ✅ **Sprint 5 — CLOSED** |
| G-P0-07 | **SSE consumer in web shell** | Experience | ENG-0305, watch | `useWorkspaceSse` subscribes to patch stream | Continuous intelligence | ✅ **Sprint 5 — CLOSED** |
| G-P0-08 | **Registry defect — Reasoning entries** | Implementation Program | `03_REASONING_CAPABILITIES.md` | Was duplicate of Intelligence file | Gap matrix accuracy | ✅ **Sprint 0 — CLOSED** |

---

## P1 — Release-Critical

| # | Gap | Layer | ENG ID | Notes | Sprint Owner |
|---|-----|-------|--------|-------|--------------|
| G-P1-01 | Platform Core Coordinator | Core | ENG-0000 | `app/core_coordinator.py` live | ✅ **Sprint 1 — partial** |
| G-P1-02 | Experience Coordinator | Experience | ENG-0300 | `experience/coordinator.py` live | ✅ **Sprint 4 — partial** |
| G-P1-03 | Presentation Coordinator | Presentation | ENG-0400 | `presentation/coordinator.py` live | ✅ **Sprint 5 — partial** |
| G-P1-04 | Engineering OS Coordinator | OS | ENG-0700 | `engineering_os/coordinator.py` live | ✅ **Sprint 6 — partial** |
| G-P1-05 | Enterprise Coordinator | Enterprise | ENG-0800 | `enterprise/coordinator.py` live | ✅ **Sprint 7 — partial** |
| G-P1-06 | Capability Runtime | OS | ENG-0710 | `engineering_os/capability_runtime.py` live | ✅ **Sprint 6 — partial** |
| G-P1-07 | Command Bus | OS | ENG-0712 | `engineering_os/command_bus.py` live | ✅ **Sprint 6 — partial** |
| G-P1-08 | Licensing Platform | Enterprise | ENG-0808 | `enterprise/licensing.py` live | ✅ **Sprint 7 — partial** |
| G-P1-09 | Portfolio Management | Enterprise | ENG-0812 | `enterprise/portfolio.py` on materialized store | ✅ **Sprint 7 — partial** |
| G-P1-10 | Scenario Engine | Reasoning | ENG-0208 | `reasoning/scenario_engine.py` | ✅ **Sprint 3 — partial** |
| G-P1-11 | Capability Intelligence | Intelligence | ENG-0114 | Intelligence coordinator facade | ✅ **Sprint 2 — partial** |
| G-P1-12 | Decision actions → backend | Experience | ENG-0305 | UI wired to v1 decision API (Sprint 5) | ✅ **Sprint 4+5 — CLOSED** |

---

## P2 — Gen5 Completion (Sprint 11)

| # | Gap | Layer | ENG ID | Sprint Owner |
|---|-----|-------|--------|--------------|
| G-P2-01 | Engineering Memory (full) | Core | ENG-0004 | **Sprint 11** |
| G-P2-02 | Scanner Registry (formal API) | Core | ENG-0010 | **Sprint 11** |
| G-P2-03 | Plugin Registry (production) | Core | ENG-0009 | **Sprint 11** |
| G-P2-04 | Repository Intelligence (VPAS-complete) | Intelligence | ENG-0101 | **Sprint 11** |
| G-P2-05 | Knowledge Graph | Intelligence | VPAS §34 | **Sprint 11** |
| G-P2-06 | Engineering DNA / Topology | Intelligence | VPAS §35–36 | **Sprint 11** |
| G-P2-07 | Delivery Intelligence | Intelligence | ENG-0106 | **Sprint 11** |
| G-P2-08 | Layout Engine | Experience | ENG-0306 | **Sprint 11** |
| G-P2-09 | Experience Search UI | Experience | ENG-0310 | **Sprint 11** |
| G-P2-10 | Integration API parity | Presentation | ENG-0407 | **Sprint 11** |
| G-P2-11 | PDF export | Presentation | ENG-0414 | **Sprint 11** |
| G-P2-12 | Feature flags runtime | OS | ENG-0714 | **Sprint 11** (catalog sync + depth) |
| G-P2-13 | System configuration manager | OS | ENG-0715 | **Sprint 11** |
| G-P2-14 | API gateway runtime | OS | ENG-0716 | **Sprint 11** |
| G-P2-15 | Background services | OS | ENG-0718 | **Sprint 11** |
| G-P2-16 | Operations manager | OS | ENG-0719 | **Sprint 11** |
| G-P2-17 | Enterprise analytics | Enterprise | ENG-0813 | **Sprint 11** (promote Gen6 → implemented) |
| G-P2-18 | FleetPatternAggregator (2031 amend A) | Intelligence | close-out §4.3 | **Sprint 11** |

---

## P3 — Gen6–Gen8 Depth Promotion (Sprint 11)

| Gap | ENG ID / Gen | Sprint Owner |
|-----|--------------|--------------|
| Catalog sync (7 false missing) | ENG-0700/0710/0712/0714/0800/0808/0812 | **Sprint 11 Phase 11.0** |
| Licensing Runtime | ENG-0709 | **Sprint 11 Phase 11.1** |
| Widget SDK depth | ENG-0404 Gen6 | **Sprint 11 Phase 11.6** |
| IDE full integration depth | ENG-0409 Gen6 | **Sprint 11 Phase 11.6** |
| Experience Analytics depth | ENG-0311 Gen6 | **Sprint 11 Phase 11.5** |
| Capability Packs depth | ENG-0809 Gen6 | **Sprint 11 Phase 11.8** |
| Cluster runtime depth | ENG-0717 Gen6 | **Sprint 11 Phase 11.7** |
| Upgrade manager | ENG-0721 Gen6 | **Sprint 11 Phase 11.1** |
| Slack/Teams renderer depth | ENG-0415 Gen7 | **Sprint 11 Phase 11.6** |
| Wallboard depth | ENG-0416 Gen7 | **Sprint 11 Phase 11.6** |
| Mobile renderer depth | ENG-0417 Gen8 | **Sprint 11 Phase 11.6** |

---

## P4 — Future Evolution (Part 09)

All ENG-0900–0907 — **Missing by design** until Gen10 program.

---

## Closed Gaps (repository-verified ✅)

| Capability | Evidence |
|------------|----------|
| Compute Plane | NE-8 launch sign-off, 6-stage pipeline |
| Persistence Plane | IntelligenceStore SSOT, Postgres pilot |
| Engineering Workspace | WorkspaceService, Face pipeline |
| Snapshot Store | SnapshotStore, tiered files |
| Projection Builder + Widget Registry | 65 widgets, S10 RC |
| Web Dashboard + CLI | `dashboard/web/`, `cli/app.py` |
| MCP Server | `integrations/mcp_server.py` |
| SARIF Renderer | `reports/sarif.py` |
| Import law (presentation) | `test_layer_imports_green.py` PASS |
| TierFeatureGate + Adaptive backend | `test_2031_architecture_green.py` PASS |
| Native Engine NE-1…NE-8 | `NATIVE_ENGINE_LAUNCH_SIGNOFF.md` |

---

## Gap Closure Rules

1. Cursor inspects code — never assumes  
2. Close checkbox only with test or route evidence  
3. Never delete VPAS requirements  
4. VPAS correct when repository differs — repository adapts
