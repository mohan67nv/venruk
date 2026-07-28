# Implementation Matrix — VPAS Capability → Repository Map

**Date:** 2026-07-05 (Sprint 0 update)  
**Verifier:** Cursor  
**Capabilities tracked:** 116 (103 registry + 13 Reasoning ENG-02xx)  
**Status legend:** ✅ Implemented · 🟡 Partial · ⬜ Missing · 🔴 Deprecated

---

## Layer Rollup

| Layer | VPAS | Registry | Implemented | Partial | Missing | Layer % |
|-------|------|----------|-------------|---------|---------|---------|
| Part 01 Foundation | ✅ | N/A | — | 6 | 1 | 58% |
| Part 02 Platform Core | ✅ | 12 | 4 | 8 | 0 | 67% |
| Part 03 Platform Intelligence | ✅ | 15 | 0 | 15 | 0 | 50% |
| Part 04 Engineering Reasoning | ✅ | 13 | 0 | 13 | 0 | 50% |
| Part 05 Engineering Experience | ✅ | 11 | 0 | 11 | 0 | 50% |
| Part 06 Presentation Platform | ✅ | 18 | 6 | 8 | 4 | 68% |
| Part 07 Engineering OS | ✅ | 22 | 0 | 12 | 10 | 42% |
| Part 08 Enterprise Platform | ✅ | 16 | 0 | 11 | 5 | 47% |
| Part 09 Future Evolution | ✅ | 8 | 0 | 0 | 8 | 0% |
| **Total** | | **116** | **10** | **68** | **38** | **~51%** |

Module mapping: `04_MODULE_MAPPING.md` (Sprint 0).  
Live trackers: `livetracker/` — [Part 02](./livetracker/PART_02_PLATFORM_CORE_GAP_TRACKER.md) · [Part 03](./livetracker/PART_03_INTELLIGENCE_GAP_TRACKER.md)

---

## Part 02 — Platform Core

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0000 | Platform Core Coordinator | 🟡 | `app/core_coordinator.py`, `intelligence/coordinator.py` (seam) | `test_sprint1_platform_core_green.py`, `test_sprint15_platform_core_hardening_green.py` |
| ENG-0001 | Compute Plane | ✅ | `pipeline/`, `stages/`, `scanners/` | NE gates, `tests/unit/pipeline/` |
| ENG-0002 | Persistence Plane | ✅ | `store/_filesystem.py`, `store/_postgres.py` | `tests/unit/store/` |
| ENG-0003 | Engineering Workspace | ✅ | `workspace/`, `app/workspace_service.py` | `tests/unit/workspace/` |
| ENG-0004 | Engineering Memory | 🟡 | `intelligence/memory_store.py`, `platform/engineering_memory_bridge.py` | `test_sprint1_platform_core_green.py` |
| ENG-0005 | Snapshot Store | ✅ | `contracts/snapshot.py` | `test_snapshot_integrity_green.py` |
| ENG-0006 | Event Bus | 🟡 | `contracts/event_bus.py`, `platform/event_spine.py`, `platform/sse.py`, `platform/event_bus.py` | `test_sprint1_platform_core_green.py` |
| ENG-0007 | Contract Plane | 🟡 | `contracts/` + `intelligence_bundle.py`, `platform_core.py` | `test_sprint1_platform_core_green.py`, `test_sprint15_platform_core_hardening_green.py` |
| ENG-0008 | Capability Registry | 🟡 | `platform/eng_capability_registry.py`, `eng_capability_catalog.py` (116) | `test_sprint1_platform_core_green.py`, `test_sprint15_platform_core_hardening_green.py` |
| ENG-0009 | Plugin Registry | 🟡 | `plugins/platform_registry.py`, `plugins/registry.py` | `test_sprint1_platform_core_green.py` |
| ENG-0010 | Scanner Registry | 🟡 | `scanners/registry.py` | `test_sprint1_platform_core_green.py` |
| ENG-0011 | Platform Policies | 🟡 | `governance/`, `platform/policy_integration.py` | `test_sprint1_platform_core_green.py` |

---

## Part 03 — Platform Intelligence

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0100 | Intelligence Coordinator | 🟡 | `intelligence/coordinator.py`, `intelligence/domains/` | `test_sprint2_platform_intelligence_green.py` |
| ENG-0101 | Repository Intelligence | 🟡 | `intelligence/repository/` | unit intelligence |
| ENG-0102 | Engineering Intelligence | 🟡 | `intelligence/services/`, `intelligence/platform/` | bundle tests |
| ENG-0103 | Security Intelligence | 🟡 | scanners + specialists security | scanner tests |
| ENG-0104 | Architecture Intelligence | 🟡 | `scanners/architecture/`, specialists | `test_architecture.py` |
| ENG-0105 | Quality Intelligence | 🟡 | `scanners/quality/`, `scoring/` | quality tests |
| ENG-0106 | Delivery Intelligence | 🟡 | `analytics/dora.py`, workflow | minimal |
| ENG-0107 | Business Intelligence | 🟡 | `intelligence/business_impact.py` | 2031 persona matrix |
| ENG-0108 | Organization Intelligence | 🟡 | `intelligence/organization/`, `fabric/` | fabric tests |
| ENG-0109 | Memory Intelligence | 🟡 | `intelligence/fingerprint.py`, `memory_store.py` | Y32 tests |
| ENG-0110 | Conversation Intelligence | 🟡 | `intelligence/conversation/`, `copilot/` | copilot tests |
| ENG-0111 | AI Intelligence | 🟡 | `ai/`, `copilot/security/` | AI budget tests |
| ENG-0112 | Observability Intelligence | 🟡 | `platform/slo_monitor.py` | P6-10 SLA tests |
| ENG-0113 | Policy Intelligence | 🟡 | `governance/`, specialists | governance tests |
| ENG-0114 | Capability Intelligence | 🟡 | `intelligence/capability_intelligence.py` | `test_sprint2_platform_intelligence_green.py` |

---

## Part 04 — Engineering Reasoning

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0200 | Reasoning Layer | 🟡 | `reasoning/__init__.py` | Y35, Sprint 3 |
| ENG-0201 | Reasoning Coordinator | 🟡 | `reasoning/coordinator.py` | Sprint 3 |
| ENG-0202 | Reasoning Strategy Registry | 🟡 | `reasoning/strategy_registry.py` | Sprint 3 |
| ENG-0204 | Reasoning Engines | 🟡 | `reasoning/`, `fabric/reasoning_engine.py` (org) | Y35, Sprint 3 |
| ENG-0205 | Reasoning Graph | 🟡 | `reasoning/reasoning_graph.py`, `intelligence/graph.py` | Sprint 3 |
| ENG-0206 | Decision Intelligence | 🟡 | `reasoning/comparative_decision.py`, `reasoning/decision_intelligence.py` | Y35, Sprint 3 |
| ENG-0207 | Prediction Engine | 🟡 | `reasoning/prediction_engine.py`, `reasoning/prediction_models.py` | 2031 arch, Sprint 3 |
| ENG-0208 | Scenario Engine | 🟡 | `reasoning/scenario_engine.py` | Sprint 3 |
| ENG-0209 | Recommendation Engine | 🟡 | `reasoning/recommendation_engine.py` | Sprint 3 |
| ENG-0210 | Reasoning Explainability | 🟡 | `reasoning/explainability.py`, `intelligence/explainability/` (GA-7E) | Y35 |
| ENG-0211 | Reasoning Governance | 🟡 | `reasoning/governance.py` | Sprint 3 |
| ENG-0212 | Reasoning Observability | 🟡 | `reasoning/observability.py` | Sprint 3 |
| ENG-0213 | Reasoning Runtime | 🟡 | `reasoning/runtime.py` | Sprint 3 |

---

## Part 05 — Engineering Experience

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0300 | Experience Coordinator | 🟡 | `experience/coordinator.py` | Sprint 4 |
| ENG-0301 | Context Engine | 🟡 | `experience/context_engine.py`, `copilot/context/` | Sprint 4 |
| ENG-0302 | Intent Engine | 🟡 | `platform/intent.py` | Y33, Sprint 4 |
| ENG-0303 | Experience Engine | 🟡 | `platform/composition.py` | Y33, Sprint 4 |
| ENG-0304 | Personalization Engine | 🟡 | `platform/personalization.py` | Y33, Sprint 4 |
| ENG-0305 | Adaptive Composition | 🟡 | `platform/composition.py`, `tier_gate.py` — **UI wire Sprint 5** | 2031 arch, Sprint 4 |
| ENG-0306 | Layout Engine | 🟡 | `experience/layout_engine.py` | Sprint 4 |
| ENG-0307 | Notification Engine | 🟡 | `dashboard/notify_routes.py` | FND5 tests |
| ENG-0308 | Workspace Memory | 🟡 | `experience/workspace_memory.py` | Sprint 4 |
| ENG-0309 | Workspace Navigation | 🟡 | `experience/navigation.py` | Sprint 4 |
| ENG-0310 | Experience Search | 🟡 | `experience/search.py` — UI wire Sprint 5 | Sprint 4 |
| ENG-0311 | Experience Analytics | ⬜ | Gen6 | — |

---

## Part 06 — Presentation Platform

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0400 | Presentation Coordinator | 🟡 | `app/face_service.py` | face tests |
| ENG-0401 | Engineering Projection | ✅ | `projections/engineering_projection.py` | projections |
| ENG-0402 | Projection Builder | ✅ | `projections/builder.py` | batch tests |
| ENG-0403 | Widget Registry | ✅ | `widget_catalog.py`, `dashboard/web/` | S5–S10 |
| ENG-0404 | Widget SDK | ⬜ | Gen6 | — |
| ENG-0405 | Rendering Engine | 🟡 | React shell | S10 RC |
| ENG-0406 | Export Engine | 🟡 | `reports/` | reports tests |
| ENG-0407 | REST API | 🟡 | `dashboard/server.py`, `api/server.py`, `v1_routes.py` | dashboard/api |
| ENG-0408 | MCP Server | ✅ | `integrations/mcp_server.py` | integrations |
| ENG-0409 | IDE Integration | 🟡 | `integrations/jetbrains/` | partial |
| ENG-0410 | Web Dashboard | ✅ | `dashboard/web/` | S10 green |
| ENG-0411 | CLI Interface | ✅ | `cli/` | cli tests |
| ENG-0412 | GitHub PR Renderer | 🟡 | `review-pr`, copilot GH | ci tests |
| ENG-0413 | SARIF Renderer | ✅ | `reports/sarif.py` | SARIF tests |
| ENG-0414 | HTML/PDF Renderer | 🟡 | `reports/html.py` | partial |
| ENG-0415 | Slack/Teams | ⬜ | Gen7 | — |
| ENG-0416 | Wallboard | ⬜ | Gen7 | — |
| ENG-0417 | Mobile | ⬜ | Gen8 | — |

---

## Part 07 — Engineering Operating System

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0700 | OS Coordinator | ⬜ | — | — |
| ENG-0701 | Platform Runtime | 🟡 | `platform/health.py`, runtime orchestrator | health tests |
| ENG-0702 | Workflow Engine | 🟡 | `workflow/engine.py` | workflow tests |
| ENG-0703 | Scheduler | 🟡 | `fleet/scheduler.py` | fleet tests |
| ENG-0704 | Job Engine | 🟡 | `app/job_orchestrator.py`, `platform/queue_backend.py` | job tests |
| ENG-0705 | Agent Runtime | 🟡 | `autonomous/`, `copilot/kernel.py` | autonomous limits |
| ENG-0706 | Automation Engine | 🟡 | `fixes/autonomous.py` | fixes tests |
| ENG-0707 | User Runtime | 🟡 | `trust/identity.py` | FND3 |
| ENG-0708 | Tenant Runtime | 🟡 | `store/tenant_router.py` | enterprise tests |
| ENG-0709 | Licensing Runtime | ⬜ | billing partial only | — |
| ENG-0710 | Capability Runtime | ⬜ | — | — |
| ENG-0711 | Plugin Runtime | 🟡 | `plugins/loader.py` | plugins |
| ENG-0712 | Command Bus | ⬜ | — | — |
| ENG-0713 | Event Bus (OS) | 🟡 | `platform/event_bus.py` | — |
| ENG-0714–0721 | Flags, config, gateway, cluster, ops, health, upgrade | 🟡/⬜ | `platform/slo_monitor.py` partial | P6-10 |

---

## Part 08 — Enterprise Platform

| ID | Capability | Status | Repository Module(s) | Tests |
|----|------------|--------|----------------------|-------|
| ENG-0800 | Enterprise Coordinator | ⬜ | — | — |
| ENG-0801 | Organization Management | 🟡 | `fabric/`, `intelligence/organization/` | fabric |
| ENG-0802 | Multi-Tenancy | 🟡 | `store/tenant_router.py`, `saas/region_cells.py` | FND2/FND3 |
| ENG-0803 | Identity Management | 🟡 | `trust/jwt_auth.py` | JWT tests |
| ENG-0804 | RBAC | 🟡 | `trust/scopes.py` | RBAC tests |
| ENG-0805 | Enterprise Policy | 🟡 | `governance/` | governance |
| ENG-0806 | Compliance | 🟡 | `compliance/` | P6-10 compliance |
| ENG-0807 | Audit Platform | 🟡 | `trust/audit.py` | audit tests |
| ENG-0808 | Licensing Platform | ⬜ | — | — |
| ENG-0809 | Capability Packs | ⬜ | Gen6 | — |
| ENG-0810 | Plugin Marketplace | 🟡 | `ecosystem/marketplace.py` | ecosystem tests |
| ENG-0811 | Fleet Management | 🟡 | `fleet/` | fleet 1000/2000 |
| ENG-0812 | Portfolio Management | ⬜ | materialized views partial | — |
| ENG-0813 | Enterprise Analytics | ⬜ | Gen6 | — |
| ENG-0814 | Data Residency | 🟡 | `store/residency.py` | FND2 |
| ENG-0815 | Enterprise Administration | 🟡 | `dashboard/enterprise.py` | FND3 |

---

## Part 09 — Future Evolution

| ID | Capability | Status | Notes |
|----|------------|--------|-------|
| ENG-0900–0907 | All | ⬜ | Gen10+ — explicitly out of scope for current release |

---

## Implementation Artifact Defects (not VPAS)

| Defect | Location | Status |
|--------|----------|--------|
| Reasoning registry duplicate | `03_REASONING_CAPABILITIES.md` | ✅ Closed Sprint 0 — ENG-0200–0213 |
| Missing module mapping | `04_MODULE_MAPPING.md` | ✅ Closed Sprint 0 — 116 capabilities mapped |
| `policy/` deprecated shim | `src/venruk/policy/` | 🟡 Open — migration inventory in `04_MODULE_MAPPING.md`; execute Sprint 8 |

---

Cursor SHALL update **Implementation** and **Status** columns only. VPAS Architecture column remains ✅ frozen.
