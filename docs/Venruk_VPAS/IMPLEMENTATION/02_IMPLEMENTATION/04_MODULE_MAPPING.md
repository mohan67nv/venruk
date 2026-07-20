# Module Mapping — ENG-* → Repository Paths

**Date:** 2026-07-05  
**Verifier:** Cursor (Sprint 0)  
**Capabilities mapped:** 116 (103 registry + 13 Reasoning ENG-02xx)  
**Status legend:** ✅ Implemented · 🟡 Partial · ⬜ Missing · 🔴 Deprecated shim

---

## Purpose

Canonical ENG-* identifier → `src/venruk/` module map for Cursor implementation,
sprint execution, and architecture compliance. VPAS unchanged; mapping reflects
repository evidence as of Sprint 0.

---

## Part 02 — Platform Core

| ENG ID | Capability | Status | Primary Module(s) | Coordinator / Seam |
|--------|------------|--------|-------------------|-------------------|
| ENG-0000 | Platform Core Coordinator | 🟡 | `app/scan_service.py`, `app/workspace_service.py`, `app/face_service.py` | Sprint 1 target: `app/core_coordinator.py` |
| ENG-0001 | Compute Plane | ✅ | `pipeline/pipeline.py`, `stages/`, `scanners/` | `app/scan_service.py` |
| ENG-0002 | Persistence Plane | ✅ | `store/_filesystem.py`, `store/_postgres.py`, `store/indexes.py` | `store/` package |
| ENG-0003 | Engineering Workspace | ✅ | `workspace/models.py`, `workspace/builder.py`, `app/workspace_service.py` | `WorkspaceService` |
| ENG-0004 | Engineering Memory | 🟡 | `intelligence/memory_store.py`, `intelligence/engineering_memory.py`, `intelligence/memory_factory.py` | Memory factory |
| ENG-0005 | Engineering Snapshot Store | ✅ | `contracts/snapshot.py`, store snapshot provider | `SnapshotStore` |
| ENG-0006 | Event Bus | 🟡 | `contracts/event_bus.py`, `platform/event_bus.py`, `platform/sse.py` | FaceEventBus · ScanSSE · OutcomeBus |
| ENG-0007 | Contract Plane | 🟡 | `contracts/snapshot.py`, `contracts/events.py`, `contracts/scan_report/`, `contracts/scan_lifecycle.py` | `contracts/` |
| ENG-0008 | Capability Registry | ⬜ | `platform/capability_inventory.py` (non-VPAS), `copilot/capabilities/registry.py` | Sprint 1 target |
| ENG-0009 | Plugin Registry | 🟡 | `plugins/registry.py`, `plugins/loader.py` | `plugins/` |
| ENG-0010 | Scanner Registry | 🟡 | `scanners/` (implicit), scanner benchmark gates | `scanners/` |
| ENG-0011 | Platform Policies | 🟡 | `governance/evaluator.py`, `governance/registry.py` | `governance/` |

---

## Part 03 — Platform Intelligence

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0100 | Intelligence Coordinator | 🟡 | `intelligence/coordinator.py`, `intelligence/domains/` | Sprint 2 — coordinator + domain registry |
| ENG-0101 | Repository Intelligence | 🟡 | `intelligence/repository/`, `intelligence/domains/` | 119+ file tree + facade |
| ENG-0102 | Engineering Intelligence | 🟡 | `intelligence/services/`, `dna_topology.py` | Bundle + DNA/topology (Sprint 2) |
| ENG-0103 | Security Intelligence | 🟡 | `intelligence/domains/security.py`, scanners | Facade + scanner findings |
| ENG-0104 | Architecture Intelligence | 🟡 | `intelligence/domains/architecture.py`, `scanners/architecture/` | Topology hotspots |
| ENG-0105 | Quality Intelligence | 🟡 | `intelligence/domains/quality.py`, `scoring/` | Facade |
| ENG-0106 | Delivery Intelligence | 🟡 | `analytics/dora.py`, `services/delivery.py`, `domains/delivery.py` | DORA proxy (Sprint 2) |
| ENG-0107 | Business Intelligence | 🟡 | `intelligence/business_impact.py` | BFF route exists |
| ENG-0108 | Organization Intelligence | 🟡 | `intelligence/organization/`, `fabric/fabric.py` | |
| ENG-0109 | Memory Intelligence | 🟡 | `intelligence/fingerprint.py`, `intelligence/memory_store.py` | |
| ENG-0110 | Conversation Intelligence | 🟡 | `intelligence/conversation/`, `copilot/conversation/` | |
| ENG-0111 | AI Intelligence | 🟡 | `ai/router.py`, `ai/budget.py`, `copilot/security/` | |
| ENG-0112 | Observability Intelligence | 🟡 | `platform/slo_monitor.py`, `platform/slo.py` | |
| ENG-0113 | Policy Intelligence | 🟡 | `governance/`, specialist policy evaluation | |
| ENG-0114 | Capability Intelligence | 🟡 | `intelligence/capability_intelligence.py` | Sprint 2 — registry maturity report |

---

## Part 04 — Engineering Reasoning

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0200 | Reasoning Layer | 🟡 | `reasoning/__init__.py` | Sprint 3 — ENG-0200 facade exports coordinator + runtime |
| ENG-0201 | Reasoning Coordinator | 🟡 | `reasoning/coordinator.py` | Sprint 3 — `reason()` canonical entry |
| ENG-0202 | Reasoning Strategy Registry | 🟡 | `reasoning/strategy_registry.py` | Sprint 3 — built-in strategies |
| ENG-0204 | Reasoning Engines | 🟡 | `reasoning/`, `fabric/reasoning_engine.py` | Finding vs org boundary |
| ENG-0205 | Reasoning Graph | 🟡 | `reasoning/reasoning_graph.py`, `intelligence/graph.py` | Sprint 3 graph consumer |
| ENG-0206 | Decision Intelligence | 🟡 | `reasoning/comparative_decision.py`, `reasoning/decision_intelligence.py` | Sprint 3 — intelligence shim deprecated |
| ENG-0207 | Prediction Engine | 🟡 | `reasoning/prediction_engine.py`, `reasoning/prediction_models.py` | Sprint 3 — intelligence shim deprecated |
| ENG-0208 | Scenario Engine | 🟡 | `reasoning/scenario_engine.py` | Sprint 3 — MVP what-if |
| ENG-0209 | Recommendation Engine | 🟡 | `reasoning/recommendation_engine.py` | Sprint 3 |
| ENG-0210 | Reasoning Explainability | 🟡 | `reasoning/explainability.py`, `intelligence/explainability/` (GA-7E) | Face trail vs GA-7E boundary |
| ENG-0211 | Reasoning Governance | 🟡 | `reasoning/governance.py` | Sprint 3 |
| ENG-0212 | Reasoning Observability | 🟡 | `reasoning/observability.py` | Sprint 3 |
| ENG-0213 | Reasoning Runtime | 🟡 | `reasoning/runtime.py` | Sprint 3 orchestrator |

---

## Part 05 — Engineering Experience

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0300 | Experience Coordinator | 🟡 | `experience/coordinator.py` | Sprint 4 — `compose()` canonical entry |
| ENG-0301 | Context Engine | 🟡 | `experience/context_engine.py`, `copilot/context/` | Sprint 4 facade |
| ENG-0302 | Intent Engine | 🟡 | `platform/intent.py` | Wired in coordinator |
| ENG-0303 | Experience Engine | 🟡 | `platform/composition.py` | ExperienceEngine in coordinator |
| ENG-0304 | Personalization Engine | 🟡 | `platform/personalization.py`, `platform/feedback.py` | Wired in coordinator |
| ENG-0305 | Adaptive Composition Engine | 🟡 | `platform/composition.py`, `platform/tier_gate.py` | UI wire Sprint 5 |
| ENG-0306 | Layout Engine | 🟡 | `experience/layout_engine.py` | Sprint 4 — tier × intent zones |
| ENG-0307 | Notification Engine | 🟡 | `dashboard/notify_routes.py` | |
| ENG-0308 | Workspace Memory | 🟡 | `experience/workspace_memory.py` | Sprint 4 session continuity |
| ENG-0309 | Workspace Navigation | 🟡 | `experience/navigation.py` | Sprint 4 modes + deep links |
| ENG-0310 | Experience Search | 🟡 | `experience/search.py` | Sprint 4 BFF route |
| ENG-0311 | Experience Analytics | ⬜ | — | Gen6 — Sprint 10+ |

---

## Part 06 — Presentation Platform

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0400 | Presentation Coordinator | 🟡 | `app/face_service.py` | |
| ENG-0401 | Engineering Projection Engine | ✅ | `projections/engineering_projection.py` | |
| ENG-0402 | Projection Builder | ✅ | `projections/builder.py`, `projections/widget_catalog.py` | |
| ENG-0403 | Widget Registry | ✅ | `projections/widget_catalog.py`, `dashboard/web/` | |
| ENG-0404 | Widget SDK | ⬜ | — | Gen6 |
| ENG-0405 | Rendering Engine | 🟡 | `dashboard/web/` React shell | |
| ENG-0406 | Export Engine | 🟡 | `reports/generator.py`, `reports/` | |
| ENG-0407 | REST API | 🟡 | `dashboard/server.py`, `api/server.py`, `dashboard/v1_routes.py` | Frontend wire Sprint 5 |
| ENG-0408 | MCP Server | ✅ | `integrations/mcp_server.py` | |
| ENG-0409 | IDE Integration | 🟡 | `integrations/jetbrains/` | VS Code via MCP |
| ENG-0410 | Web Dashboard | ✅ | `dashboard/web/` | |
| ENG-0411 | CLI Interface | ✅ | `cli/app.py`, `cli/commands/` | |
| ENG-0412 | GitHub PR Renderer | 🟡 | `copilot/integrations/`, review-pr workflow | |
| ENG-0413 | SARIF Renderer | ✅ | `reports/sarif.py` | |
| ENG-0414 | HTML/PDF Renderer | 🟡 | `reports/html.py` | PDF partial |
| ENG-0415 | Slack/Teams Renderer | ⬜ | — | Gen7 |
| ENG-0416 | Wallboard Renderer | ⬜ | — | Gen7 |
| ENG-0417 | Mobile Renderer | ⬜ | — | Gen8 |

---

## Part 07 — Engineering Operating System

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0700 | Engineering OS Coordinator | ⬜ | — | Sprint 6 target |
| ENG-0701 | Platform Runtime | 🟡 | `platform/health.py`, `app/runtime` patterns | |
| ENG-0702 | Workflow Engine | 🟡 | `workflow/engine.py` | |
| ENG-0703 | Scheduler | 🟡 | `fleet/scheduler.py` | |
| ENG-0704 | Job Engine | 🟡 | `app/job_orchestrator.py`, `platform/queue_backend.py` | |
| ENG-0705 | Agent Runtime | 🟡 | `autonomous/engine.py`, `copilot/kernel.py` | |
| ENG-0706 | Automation Engine | 🟡 | `fixes/autonomous.py`, `platform/scan_manager.py` | |
| ENG-0707 | User Runtime | 🟡 | `trust/identity.py` | |
| ENG-0708 | Tenant Runtime | 🟡 | `store/tenant_router.py`, `saas/region_cells.py` | |
| ENG-0709 | Licensing Runtime | ⬜ | `saas/control_plane.py` (billing partial) | Sprint 7 |
| ENG-0710 | Capability Runtime | ⬜ | — | Sprint 6 target |
| ENG-0711 | Plugin Runtime | 🟡 | `plugins/loader.py` | |
| ENG-0712 | Command Bus | ⬜ | — | Sprint 6 target |
| ENG-0713 | Event Bus (OS) | 🟡 | `platform/event_bus.py` | Outcome ingestion |
| ENG-0714 | Feature Flags | 🟡 | — | Sprint 6 target |
| ENG-0715 | System Configuration | 🟡 | `core/config.py` | Partial |
| ENG-0716 | API Gateway Runtime | 🟡 | `api/server.py`, `dashboard/server.py` | Partial |
| ENG-0717 | Cluster Runtime | ⬜ | — | Gen6 |
| ENG-0718 | Background Services | 🟡 | `platform/scan_manager.py`, watch paths | Partial |
| ENG-0719 | Operations Manager | 🟡 | `platform/slo_monitor.py` | Partial |
| ENG-0720 | System Health | 🟡 | `platform/health.py` | Partial |
| ENG-0721 | Upgrade Manager | ⬜ | — | Gen6 |

---

## Part 08 — Enterprise Platform

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0800 | Enterprise Coordinator | 🟡 | `enterprise/coordinator.py` | Sprint 7 target |
| ENG-0801 | Organization Management | 🟡 | `fabric/`, `intelligence/organization/` | |
| ENG-0802 | Multi-Tenancy | 🟡 | `store/tenant_router.py`, `saas/region_cells.py` | |
| ENG-0803 | Identity Management | 🟡 | `trust/jwt_auth.py`, `trust/identity.py` | |
| ENG-0804 | RBAC Authorization | 🟡 | `trust/scopes.py`, `dashboard/enterprise.py` | |
| ENG-0805 | Enterprise Policy Engine | 🟡 | `governance/` | Use `governance/` not `policy/` |
| ENG-0806 | Compliance Management | 🟡 | `compliance/` | |
| ENG-0807 | Audit Platform | 🟡 | `trust/audit.py` | |
| ENG-0808 | Licensing Platform | 🟡 | `enterprise/licensing.py` | Sprint 7 |
| ENG-0809 | Capability Packs | ⬜ | — | Gen6 |
| ENG-0810 | Plugin Marketplace | 🟡 | `ecosystem/marketplace.py` | |
| ENG-0811 | Fleet Management | 🟡 | `fleet/` | Proven 1000/2000 |
| ENG-0812 | Portfolio Management | 🟡 | `enterprise/portfolio.py` | Sprint 7 |
| ENG-0813 | Enterprise Analytics | ⬜ | — | Gen6 |
| ENG-0814 | Data Residency | 🟡 | `store/residency.py`, `store/tiers.py` | |
| ENG-0815 | Enterprise Administration | 🟡 | `dashboard/enterprise.py`, `saas/control_plane.py` | |

---

## Part 09 — Future Evolution

| ENG ID | Capability | Status | Primary Module(s) | Notes |
|--------|------------|--------|-------------------|-------|
| ENG-0900 | Future Evolution Coordinator | ⬜ | `intelligence/evolution/` (stub) | Gen10 |
| ENG-0901 | Engineering Genome | ⬜ | — | Gen10 |
| ENG-0902 | Knowledge Commons | ⬜ | — | Gen10 |
| ENG-0903 | Autonomous Engineering | ⬜ | `autonomous/` (CLI only) | Gen10 |
| ENG-0904 | Federated Engineering | ⬜ | — | Gen10 |
| ENG-0905 | Engineering Civilization | ⬜ | — | Gen10 |
| ENG-0906 | Evolution Runtime | ⬜ | — | Gen10 |
| ENG-0907 | Genome Registry | ⬜ | — | Gen10 |

---

## Cross-Cutting Foundation (Part 01 — no ENG-ID)

| Concern | Status | Primary Module(s) |
|---------|--------|-------------------|
| Trust / encryption | 🟡 | `trust/encryption.py`, `trust/gdpr_scale.py` |
| Compliance | 🟡 | `compliance/` |
| Core config | 🟡 | `core/config.py`, `core/cache.py` |
| Import law | ✅ | `tests/architecture/layer_import_law.py` |

---

## Event Bus Boundary Map (G-P0-03)

| Bus Name | Module | Scope | Sprint Owner |
|----------|--------|-------|--------------|
| FaceEventBus | `contracts/event_bus.py` | Face/workspace domain events | Sprint 1 (document) · Sprint 6 (route) |
| ScanSSE | `platform/sse.py` | Scan lifecycle SSE streams | Sprint 1 (document) · Sprint 6 (route) |
| OutcomeBus | `platform/event_bus.py` | Outcome ingestion, fleet materializer | Sprint 1 (document) · Sprint 6 (route) |

---

## policy/ → governance/ Migration Inventory (V-05)

**Remediation sprint:** Sprint 8 (MVP Freeze hygiene) — inventory produced Sprint 0.

| File | Import | Replacement | Priority |
|------|--------|-------------|----------|
| `src/venruk/api/server.py` | `venruk.policy.engine.PolicyEngine` | `venruk.governance.PolicyEngine` | P2 |
| `src/venruk/cli/commands/ci.py` | `venruk.policy.engine` | `venruk.governance` | P2 |
| `src/venruk/dashboard/v1_routes.py` | `venruk.policy.natural_language` | `venruk.governance.natural_language` | P2 |
| `src/venruk/integrations/mcp_server.py` | `venruk.policy.engine` | `venruk.governance` | P2 |
| `tests/architecture/test_2031_architecture_green.py` | `venruk.policy.natural_language` | `venruk.governance.natural_language` | P2 |
| `tests/architecture/test_2031_architecture_red.py` | `venruk.policy.natural_language` | `venruk.governance.natural_language` | P2 |
| `tests/unit/platform/test_y36_capabilities_green.py` | `venruk.policy.natural_language` | `venruk.governance.natural_language` | P2 |
| `tests/integration/test_intelligence_pipeline.py` | `venruk.policy.engine` | `venruk.governance` | P2 |
| `src/venruk/policy/__init__.py` | Deprecated shim | Remove after all callers migrated | P3 |

**Reference:** `docs/adr/ADR-009-governance-domain.md`

**Rule:** New code SHALL import `venruk.governance` only. Shim remains until Sprint 8.

---

## Mapping Rules

1. Cursor updates this file when repository modules change.
2. Primary module is the implementation owner path — not every consumer.
3. Coordinator targets (`Sprint N target`) are planned paths, not yet in repo.
4. VPAS documents are not modified by this mapping.

---

**Total mapped:** 116 capabilities · **Sprint 0 verified:** 2026-07-05
