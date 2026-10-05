# ==============================================================================
# MASTER VPAS SPRINT PLAN
# ==============================================================================
#
# Document : 11_MASTER_VPAS_SPRINT_PLAN.md
#
# Version : 1.0
#
# Status : Canonical Engineering Execution Roadmap
#
# Owner : Venruk Architecture Board
#
# Date : 2026-07-05
#
# Related VPAS :
#
# Entire frozen VPAS (`docs/Venruk_VPAS/`)
#
# Related Implementation Artifacts :
#
# • 00_BUILD_ORDER.md
# • 01_IMPLEMENTATION_MATRIX.md
# • 02_GAP_MATRIX.md
# • 03_DEPENDENCY_GRAPH.md
# • 05_CODEBASE_STATUS.md
# • 07_ARCHITECTURE_COMPLIANCE.md
# • 10_CURSOR_REPOSITORY_AUDIT.md
# • PRODUCT_CAPABILITIES/00_PRODUCT_CAPABILITY_CATALOG.md
#
# ==============================================================================
#
# Purpose
#
# This document is the canonical engineering implementation roadmap for Venruk.
# It translates the frozen VPAS architecture into a dependency-driven,
# incremental implementation plan suitable for engineering planning, Cursor
# implementation, release planning, architecture compliance, and progress
# tracking.
#
# VPAS is architecturally frozen. Implementation adapts to VPAS — never the
# reverse.
#
# ==============================================================================

# Executive Summary

| Metric | Value | Source |
|--------|-------|--------|
| Registry capabilities | 103 ENG-* IDs | Capability Registry |
| Reasoning capabilities (VPAS Part 04) | 12 (pending ENG-02xx registry fix) | Implementation Matrix §Part 04 |
| Weighted implementation coverage | **~51%** | 05_CODEBASE_STATUS.md |
| Architecture compliance | **~74%** | 07_ARCHITECTURE_COMPLIANCE.md |
| Open gaps (missing + partial-with-gaps) | **60** | 02_GAP_MATRIX.md |
| P0 blockers | **8** | 02_GAP_MATRIX.md |
| Closed capabilities (do not re-plan) | **10** | 02_GAP_MATRIX.md §Closed Gaps |

**Vision anchor (2031/35):** Venruk must be robust, intelligent, risk-free, and
friendly. Every sprint produces a **deployable engineering milestone** — not
document-grouped busywork. Repository evidence drives priority; VPAS drives
architecture.

---

# Planning Rules (Binding)

1. Follow VPAS Build Order — never violate architectural dependencies.
2. Every sprint references ENG-* capability identifiers from the Capability Registry.
3. Only schedule **Missing** or **Partially Implemented** capabilities.
4. **Do not** re-plan closed capabilities (Compute Plane, Persistence, Workspace,
   Snapshot, Projection Builder, Widget Registry, Web Dashboard, CLI, MCP, SARIF, etc.).
5. Group by engineering value and dependency completion — not by VPAS document.
6. Product Capabilities (PC-01…PC-05) consume VPAS; they do not modify architecture.
7. If repository conflicts with VPAS, schedule repository alignment — not architecture change.
8. **Sprint close:** update `02_IMPLEMENTATION/livetracker/` for the affected VPAS part(s), then sync `01_IMPLEMENTATION_MATRIX.md`, `04_MODULE_MAPPING.md`, and `05_CODEBASE_STATUS.md`. See `livetracker/00_README.md` (agent-owned; user does not edit manually).

---

# Canonical Roadmap Overview

```mermaid
flowchart TB
    S0[Sprint 0<br/>Repository Alignment]
    S1[Sprint 1<br/>Platform Core Completion]
    S2[Sprint 2<br/>Platform Intelligence Completion]
    S3[Sprint 3<br/>Engineering Reasoning Foundation]
    S4[Sprint 4<br/>Engineering Experience]
    S5[Sprint 5<br/>Presentation Platform]
    S6[Sprint 6<br/>Engineering Operating System]
    S7[Sprint 7<br/>Enterprise Platform]
    S8[Sprint 8<br/>Venruk MVP Freeze]
    S9[Sprint 9<br/>Product Capabilities]
    S10[Sprint 10+<br/>Gen6–Gen8 Slices]
    S11[Sprint 11<br/>Platform Maturity]

    S0 --> S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S9 --> S10 --> S11
```

| Sprint | Name | Layer Focus | Primary Gap Priority | Target Coverage |
|--------|------|-------------|---------------------|-----------------|
| 0 | Repository Alignment | Implementation Program | G-P0-08, artifacts | Audit-ready baseline |
| 1 | Platform Core Completion | Part 02 | P0: G-P0-01…03 | Core ~85% |
| 2 | Platform Intelligence Completion | Part 03 | P1 + P2 intelligence | Intelligence ~70% |
| 3 | Engineering Reasoning Foundation | Part 04 | P0: G-P0-04…05 | Reasoning ~75% |
| 4 | Engineering Experience | Part 05 | P1 experience gaps | Experience ~80% |
| 5 | Presentation Platform | Part 06 | P0: G-P0-06…07 | Presentation ~85% |
| 6 | Engineering Operating System | Part 07 | P1: G-P1-04…07 | OS ~70% |
| 7 | Enterprise Platform | Part 08 | P1: G-P1-05…09 | Enterprise ~75% |
| 8 | Venruk MVP Freeze | All layers | P0/P1 closure | Platform ~80%+ |
| 9 | Product Capabilities | Product layer | PC-01…PC-05 + DDE | User-facing MVP |
| 10+ | Gen6–Gen8 Slices | Parts 05–08 Gen6+ | P3 partial delivery | Gen6–Gen8 stubs |
| 11 | Platform Maturity & Zero-Debt | Parts 02–08 | P2 + P3 + catalog drift | Depth ≥92% |
| Gen10 | Future Evolution | Part 09 | P4 | Gen10 program |

---

# Reasoning Capability ID Convention

`03_REASONING_CAPABILITIES.md` currently duplicates Platform Intelligence
(ENG-0100–0114) — **registry defect G-P0-08**. Until Sprint 0 repairs the
registry, Reasoning capabilities are tracked against **VPAS Part 04** with
provisional ENG-02xx IDs (implementation-program fix only; VPAS unchanged):

| ENG ID | VPAS Part 04 Doc | Capability |
|--------|------------------|------------|
| ENG-0200 | 00_REASONING_LAYER | Reasoning Layer facade |
| ENG-0201 | 01_REASONING_COORDINATOR | Reasoning Coordinator |
| ENG-0202 | 02_REASONING_STRATEGY_REGISTRY | Reasoning Strategy Registry |
| ENG-0204 | 04_REASONING_ENGINES | Reasoning Engines |
| ENG-0205 | 05_REASONING_GRAPH | Reasoning Graph |
| ENG-0206 | 06_DECISION_INTELLIGENCE | Decision Intelligence |
| ENG-0207 | 07_PREDICTION_ENGINE | Prediction Engine |
| ENG-0208 | 08_SCENARIO_ENGINE | Scenario Engine |
| ENG-0209 | 09_RECOMMENDATION_ENGINE | Recommendation Engine |
| ENG-0210 | 10_REASONING_EXPLAINABILITY | Reasoning Explainability |
| ENG-0211 | 11_REASONING_GOVERNANCE | Reasoning Governance |
| ENG-0212 | 12_REASONING_OBSERVABILITY | Reasoning Observability |
| ENG-0213 | 13_REASONING_RUNTIME | Reasoning Runtime |

Sprint 0 SHALL materialize these entries in `03_REASONING_CAPABILITIES.md`.

---

# Closed Capabilities — Excluded From All Sprints

The following are **Implemented** per repository verification. They provide
foundation for all sprints but are **not scheduled again**:

| ENG ID | Capability | Evidence |
|--------|------------|----------|
| ENG-0001 | Compute Plane | `pipeline/`, NE-1…NE-8 gates |
| ENG-0002 | Persistence Plane | `store/_filesystem.py`, `_postgres.py` |
| ENG-0003 | Engineering Workspace | `workspace/`, `WorkspaceService` |
| ENG-0005 | Engineering Snapshot Store | `contracts/snapshot.py`, `SnapshotStore` |
| ENG-0401 | Engineering Projection Engine | `projections/engineering_projection.py` |
| ENG-0402 | Projection Builder | `projections/builder.py`, 65-widget catalog |
| ENG-0403 | Widget Registry | `widget_catalog.py`, `dashboard/web/` |
| ENG-0408 | MCP Server | `integrations/mcp_server.py` |
| ENG-0410 | Web Dashboard | `dashboard/web/`, S10 RC |
| ENG-0411 | CLI Interface | `cli/app.py` |
| ENG-0413 | SARIF Renderer | `reports/sarif.py` |

---

# Sprint 0 — Repository Alignment

## Sprint Goal

Establish a verified, audit-ready implementation baseline so all subsequent
sprints execute against accurate capability status and dependency truth.

## Purpose

Align implementation program artifacts with repository reality before any
platform code sprint. Fix registry defects that corrupt gap analysis. Produce
the module mapping and reasoning ENG-02xx registry entries required for
accurate Cursor execution.

## VPAS Layers

| Part | Scope |
|------|-------|
| Part 01 | Foundation cross-cutting verification |
| Implementation Program | Registry, matrix, mapping artifacts |

## ENG-* Capabilities

| ID | Action |
|----|--------|
| G-P0-08 | Fix `03_REASONING_CAPABILITIES.md` — assign ENG-0200–0213 |
| — | Populate `04_MODULE_MAPPING.md` (implementation artifact) |
| — | Validate all 02_IMPLEMENTATION artifacts against repository |

## Repository Modules

| Module | Role |
|--------|------|
| `docs/Venruk_VPAS/IMPLEMENTATION/01_CAPABILITY_REGISTRY/` | Registry repair |
| `docs/Venruk_VPAS/IMPLEMENTATION/02_IMPLEMENTATION/` | Matrix, gap, status sync |
| `src/venruk/` | Read-only verification pass |
| `tests/architecture/` | Baseline gate confirmation |

## Current Repository Status

- Implementation coverage ~51%; architecture compliance ~74%.
- Registry defect: Reasoning file duplicates Intelligence (V-08).
- `04_MODULE_MAPPING.md` empty; ENG-ID → module map missing.
- Architecture tests green: `test_layer_imports_green.py`, `test_2031_architecture_green.py`.

## Dependencies

| Prerequisite | Status |
|--------------|--------|
| VPAS frozen | ✅ |
| Repository audit complete (01–07, 05, 10) | ✅ |
| Capability Registry scaffold | ✅ |

## Deliverables

1. Repaired `03_REASONING_CAPABILITIES.md` with ENG-0200–0213 entries.
2. Populated `04_MODULE_MAPPING.md` — ENG-* → `src/venruk/` paths.
3. Updated `01_IMPLEMENTATION_MATRIX.md` Reasoning section with ENG-02xx IDs.
4. `policy/` → `governance/` migration inventory (V-05 remediation plan).
5. Dependency violation register synced (V-01…V-10) with sprint owners.
6. Sprint 1–8 work packages confirmed from gap matrix.

## Acceptance Criteria

- [ ] Every ENG-0200–0213 entry maps to exactly one VPAS Part 04 document.
- [ ] No duplicate ENG-0100–0114 entries in Reasoning registry file.
- [ ] `04_MODULE_MAPPING.md` covers all 103 + 13 Reasoning capabilities.
- [ ] `make test-gate` architecture subset passes (baseline unchanged).
- [ ] Gap matrix P0 items each assigned to Sprint 1–5 owner.
- [ ] Closed capabilities list matches 02_GAP_MATRIX.md §Closed Gaps.

## Estimated Complexity

**Medium** — documentation and verification; minimal code change.

## Estimated Duration

**1 week** (5 engineering days).

## Risks

| Risk | Mitigation |
|------|------------|
| Registry fix introduces new capability IDs not in VPAS | Map 1:1 to Part 04 docs only; no new capabilities |
| Stale audit if repo changes during Sprint 0 | Re-run grep/tests before Sprint 1 kickoff |
| Module mapping incomplete for `intelligence/` (148 files) | Prioritize coordinator facades and P0 paths first |

## Exit Criteria

Implementation program artifacts are internally consistent; Reasoning registry
defect closed; Sprint 1 backlog is dependency-validated and ENG-ID complete.

## Next Sprint Dependencies

Sprint 1 requires ENG-02xx registry, module mapping, and confirmed P0 gap list.

---

# Sprint 1 — Platform Core Completion

## Sprint Goal

Complete Platform Core contracts, registry runtime, event spine boundaries, and
Platform Core Coordinator — unblocking all upper-layer coordinators.

## Purpose

Platform Core is the strongest layer (~72%) but three P0 gaps (G-P0-01, G-P0-02,
G-P0-03) block every coordinator. This sprint makes the engineering foundation
machine-readable and orchestratable.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 01 | 25_CROSS_CUTTING_PLATFORM_SERVICES (verification) |
| Part 02 | 10–17 Platform Core, Capability Registry, Contract Plane, Event Bus |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0008 | Missing | **Implement** — runtime ENG-ID → module registry |
| ENG-0007 | Partial | **Complete** — Contract Plane schemas and bindings |
| ENG-0006 | Partial | **Complete** — unified event spine boundaries + routing doc |
| ENG-0000 | Partial | **Implement** — Platform Core Coordinator facade |
| ENG-0004 | Partial | **Complete** — Engineering Memory Gen5 completion |
| ENG-0009 | Partial | **Complete** — Plugin Registry production API |
| ENG-0010 | Partial | **Complete** — Scanner Registry formal API |
| ENG-0011 | Partial | **Complete** — Platform Policies integration with registry |

**Excluded:** ENG-0001, ENG-0002, ENG-0003, ENG-0005 (implemented).

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `platform/capability_inventory.py` | Non-VPAS inventory | Extend or wrap → ENG-0008 runtime |
| `copilot/capabilities/registry.py` | Copilot-only | Integrate with ENG-0008 |
| `contracts/` | Partial VPAS contracts | Complete ENG-0007 |
| `contracts/event_bus.py`, `platform/event_bus.py`, `platform/sse.py` | 3 parallel buses | ENG-0006 boundary + router |
| `app/scan_service.py`, `workspace_service.py`, `face_service.py` | Separate services | ENG-0000 coordinator |
| `intelligence/memory_store.py`, `engineering_memory.py` | Partial | ENG-0004 |
| `plugins/registry.py`, `scanners/` | Implicit registries | ENG-0009, ENG-0010 |
| `governance/` | Partial policies | ENG-0011 |

## Current Repository Status

- Compute + Persistence + Workspace + Snapshot: **implemented** (foundation solid).
- ENG-0008: no runtime ENG-ID binding — blocks coordinators (G-P0-01).
- Contract Plane: `contracts/snapshot.py`, events, scan_report present; VPAS-complete set missing.
- Event Bus: Face SSE, scan SSE, outcome ingestion — uncoordinated (G-P0-03, V-04).

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| Sprint 0 registry + mapping | Sprint 0 |
| VPAS Part 02 frozen | ✅ |

## Deliverables

1. `CapabilityRegistry` runtime — ENG-* lookup, version, dependency metadata.
2. `PlatformCoreCoordinator` — single entry for scan, workspace, snapshot, registry.
3. Contract Plane completion — missing VPAS contracts + validation tests.
4. Event spine specification — bus boundaries, routing rules, OS handoff points.
5. Engineering Memory — Gen5 workspace continuity hooks wired to store.
6. Plugin + Scanner Registry APIs — register, resolve, version, audit.
7. Architecture tests for ENG-0008 and ENG-0000.

## Acceptance Criteria

- [ ] `CapabilityRegistry.get("ENG-0008")` resolves to implemented module.
- [ ] All VPAS Part 02 contracts in `contracts/` have schema tests.
- [ ] `PlatformCoreCoordinator` is the documented entry for Core operations.
- [ ] Event bus boundaries documented; no silent cross-bus drops.
- [ ] ENG-0004 memory read/write integrated in workspace pipeline.
- [ ] Plugin and scanner registration via formal API (not implicit import only).
- [ ] `05_CODEBASE_STATUS.md` Part 02 coverage ≥ 85%.

## Estimated Complexity

**High** — registry runtime touches every layer; coordinator is architectural seam.

## Estimated Duration

**3–4 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| ENG-0008 scope creep into capability implementation | Registry maps only; does not implement capabilities |
| Event bus unification breaks watch/SSE paths | Incremental boundary doc + adapter; keep existing buses |
| Breaking `FaceService` seam | Coordinator delegates to existing services; no presentation change |

## Exit Criteria

ENG-0008 runtime operational; ENG-0000 coordinator live; Contract Plane and
event spine complete; Platform Core layer ≥ 85% in codebase status.

## Next Sprint Dependencies

Sprint 2 requires ENG-0008 for Intelligence Coordinator registration and
ENG-0007 contracts for intelligence bundle schemas.

---

# Sprint 2 — Platform Intelligence Completion

## Sprint Goal

Consolidate Platform Intelligence under an Intelligence Coordinator, complete
partial subsystems, and implement Capability Intelligence — making engineering
understanding complete and queryable.

## Purpose

Intelligence is fragmented across 148 files in `intelligence/` without a named
coordinator (V-09). Upper layers (Reasoning, Experience) require a stable,
coordinated intelligence bundle. This sprint completes understanding before
decisions.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 03 | 20–37 Platform Intelligence (coordinator, domains, knowledge graph, DNA, topology) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0100 | Partial | **Implement** — Intelligence Coordinator |
| ENG-0101 | Partial | **Complete** — Repository Intelligence VPAS-complete |
| ENG-0102 | Partial | **Complete** — Engineering Intelligence |
| ENG-0103 | Partial | **Complete** — Security Intelligence isolation |
| ENG-0104 | Partial | **Complete** — Architecture Intelligence |
| ENG-0105 | Partial | **Complete** — Quality Intelligence |
| ENG-0106 | Partial | **Complete** — Delivery Intelligence (DORA, workflow) |
| ENG-0107 | Partial | **Complete** — Business Intelligence |
| ENG-0108 | Partial | **Complete** — Organization Intelligence |
| ENG-0109 | Partial | **Complete** — Memory Intelligence |
| ENG-0110 | Partial | **Complete** — Conversation Intelligence |
| ENG-0111 | Partial | **Complete** — AI Intelligence |
| ENG-0112 | Partial | **Complete** — Observability Intelligence |
| ENG-0113 | Partial | **Complete** — Policy Intelligence |
| ENG-0114 | Missing | **Implement** — Capability Intelligence |
| — | Partial | **Complete** — Engineering Knowledge Graph (VPAS §34, G-P2-05) |
| — | Partial | **Complete** — Engineering DNA / Topology (G-P2-06) |
| — | Partial | **Complete** — FleetPatternAggregator (G-P2-18, 2031 amend A) |

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `intelligence/services/bundle.py` | `derive_intelligence` without coordinator | ENG-0100 facade |
| `intelligence/repository/` | Large partial tree | ENG-0101 VPAS-complete |
| `intelligence/platform/`, `business_impact.py` | Partial | ENG-0102, ENG-0107 |
| `scanners/` + specialists | Security/arch/quality via scanners | ENG-0103–0105 facades |
| `analytics/dora.py` | Stub | ENG-0106 |
| `intelligence/organization/`, `fabric/` | Partial | ENG-0108 |
| `intelligence/memory_store.py`, `fingerprint.py` | Partial | ENG-0109 |
| `intelligence/conversation/`, `copilot/` | Partial | ENG-0110 |
| `ai/`, `copilot/security/` | Partial | ENG-0111 |
| `platform/slo_monitor.py` | Partial observability | ENG-0112 |
| `governance/` | Partial policy intel | ENG-0113 |
| — | Missing | ENG-0114 capability maturity evaluator |
| `intelligence/graph.py` | Partial | Knowledge Graph completion |

## Current Repository Status

- Layer coverage ~47–54%; 14 partial, 1 missing (ENG-0114).
- `derive_intelligence` works but bypasses named coordinator (V-09).
- Duplicate reasoning paths exist in intelligence — deferred to Sprint 3.
- 86+ intelligence unit tests; architecture 2031 tests pass.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0008 Capability Registry | Sprint 1 |
| ENG-0007 Contract Plane | Sprint 1 |
| ENG-0000 Platform Core Coordinator | Sprint 1 |

## Deliverables

1. `IntelligenceCoordinator` — registers and orchestrates ENG-0101–0114.
2. Completed intelligence domain facades with VPAS-aligned naming.
3. ENG-0114 Capability Intelligence — maturity scoring per ENG-* capability.
4. Engineering Knowledge Graph — query API over `intelligence/graph.py`.
5. Engineering DNA + Topology views in intelligence bundle.
6. Delivery Intelligence — DORA metrics wired to workflow engine data.
7. FleetPatternAggregator for fleet-scale intelligence (2031 close-out §4.3).
8. Intelligence integration tests via coordinator (not direct bundle calls).

## Acceptance Criteria

- [ ] All intelligence consumers call `IntelligenceCoordinator` (not raw bundle).
- [ ] ENG-0114 produces capability maturity report from ENG-0008 registry.
- [ ] Knowledge Graph query returns cross-domain engineering relationships.
- [ ] `derive_intelligence` output schema validated against Contract Plane.
- [ ] Delivery Intelligence exposes DORA metrics with tests.
- [ ] Intelligence layer coverage ≥ 70% in codebase status.
- [ ] No new reasoning logic in intelligence package (deferred to Sprint 3).

## Estimated Complexity

**Very High** — largest code surface (148 files); requires facade discipline.

## Estimated Duration

**4 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Intelligence/reasoning boundary blur | Strict import law; reasoning moves Sprint 3 |
| Facade over existing code without behavior change | Coordinator delegates; refactor incrementally |
| Knowledge Graph scope explosion | MVP graph queries for MVP entities only |

## Exit Criteria

Intelligence Coordinator operational; ENG-0114 live; knowledge graph queryable;
intelligence bundle is the single upstream for Reasoning (Sprint 3).

## Next Sprint Dependencies

Sprint 3 requires ENG-0100 stable bundle output and ENG-0114 for reasoning
governance inputs.

---

# Sprint 3 — Engineering Reasoning Foundation

## Sprint Goal

Establish a unified Reasoning layer — coordinator, runtime, consolidated engines,
and scenario simulation — so the platform can decide, predict, and explain before
Experience and Presentation consume decisions.

## Purpose

Reasoning is the critical P0 gap (G-P0-04, G-P0-05) at ~38% coverage with
duplicate implementations across `reasoning/` and `intelligence/` (V-02). VPAS
Part 04 is architecturally complete; the repository must consolidate under
`reasoning/` per frozen architecture. This sprint fixes the highest-severity
architecture drift.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 04 | 00–14 Reasoning (layer, coordinator, engines, graph, decision, prediction, scenario, recommendation, explainability, governance, observability, runtime) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0200 | Partial | **Implement** — Reasoning Layer facade |
| ENG-0201 | Missing | **Implement** — Reasoning Coordinator |
| ENG-0202 | Partial | **Complete** — Reasoning Strategy Registry |
| ENG-0204 | Partial | **Complete** — Reasoning Engines |
| ENG-0205 | Partial | **Complete** — Reasoning Graph |
| ENG-0206 | Partial | **Consolidate** — Decision Intelligence → `reasoning/` |
| ENG-0207 | Partial | **Consolidate** — Prediction Engine → `reasoning/` |
| ENG-0208 | Missing | **Implement** — Scenario Engine |
| ENG-0209 | Partial | **Complete** — Recommendation Engine |
| ENG-0210 | Partial | **Consolidate** — Explainability → `reasoning/` |
| ENG-0211 | Partial | **Complete** — Reasoning Governance |
| ENG-0212 | Partial | **Complete** — Reasoning Observability |
| ENG-0213 | Missing | **Implement** — Reasoning Runtime |

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `reasoning/` | 4 files, thin | ENG-0200 authority package |
| `intelligence/decision_intelligence/` | Duplicate | Merge → `reasoning/`; intelligence re-exports |
| `intelligence/prediction/` | Duplicate | Merge → `reasoning/` |
| `intelligence/explainability/` | 7 modules duplicate | Boundary: GA-7E platform vs Face trail in reasoning |
| `fabric/reasoning_engine.py` | Org-level reasoning | Document boundary vs finding-level |
| `intelligence/graph.py` | Partial graph | ENG-0205 reasoning graph consumer |
| projections recommendations | Partial | ENG-0209 completion |
| — | Missing | ENG-0208 scenario_engine |
| — | Missing | ENG-0213 reasoning runtime orchestrator |

## Current Repository Status

- Reasoning Coordinator and Runtime: **missing** (G-P0-05).
- Decision, Prediction, Explainability: **duplicated** (V-02, high debt).
- Scenario Engine: **missing** (G-P1-10).
- Tests: `test_y35_reasoning_layer_green.py`, `test_2031_architecture_green.py` pass on current thin layer.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0100 Intelligence Coordinator | Sprint 2 |
| ENG-0008 Capability Registry | Sprint 1 |
| ENG-0200–0213 registry entries | Sprint 0 |
| Contract Plane intelligence schemas | Sprint 1 |

## Deliverables

1. `ReasoningCoordinator` — single entry for all reasoning operations.
2. `ReasoningRuntime` — orchestrates strategies, engines, governance, observability.
3. Consolidated `reasoning/decision_intelligence.py` (intelligence re-exports deprecated path).
4. Consolidated `reasoning/prediction_engine.py` and `reasoning/explainability.py`.
5. `reasoning/scenario_engine.py` — what-if simulation over intelligence bundle.
6. Reasoning Strategy Registry — register, version, select strategies.
7. Reasoning Governance — approval gates for autonomous recommendations.
8. Reasoning Observability — trace, metrics, decision audit trail.
9. `FaceService` refactored to consume ReasoningCoordinator (fixes V-01).
10. Deprecation warnings on duplicate intelligence reasoning paths.

## Acceptance Criteria

- [ ] `ReasoningCoordinator.reason()` is the only decision entry point for Face.
- [ ] No duplicate Decision Intelligence implementation (V-02 closed).
- [ ] Scenario Engine produces at least one what-if path with tests.
- [ ] Reasoning Runtime handles strategy selection and engine execution.
- [ ] `test_y35_reasoning_layer_green.py` extended for coordinator + runtime.
- [ ] `test_2031_architecture_green.py` passes with reasoning seam enforced.
- [ ] Reasoning layer coverage ≥ 75% in codebase status.
- [ ] Intelligence package re-exports reasoning; no parallel decision logic.

## Estimated Complexity

**Very High** — consolidation + new runtime; highest architecture-debt sprint.

## Estimated Duration

**4–5 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Consolidation breaks copilot/decision flows | Parallel run with feature flag; deprecate gradually |
| Explainability GA-7E vs Face trail conflict | Document boundary per compliance §5 tech debt |
| Scenario Engine scope | MVP: security + quality what-if scenarios only |

## Exit Criteria

Reasoning Coordinator + Runtime operational; duplicates consolidated; Scenario
Engine live; FaceService consumes reasoning seam; V-01 and V-02 closed.

## Next Sprint Dependencies

Sprint 4 requires ENG-0213 runtime for adaptive composition decisions and
ENG-0206 decision queue for Experience actions.

---

# Sprint 4 — Engineering Experience

## Sprint Goal

Complete the adaptive engineering experience layer — coordinator, layout,
navigation, search, and workspace memory — so user intent drives intelligent
workspace composition.

## Purpose

Experience backend is partially ready (TierFeatureGate, AdaptiveComposition,
Intent) but lacks coordinator, layout engine, and wired search/navigation.
Reasoning must precede Experience per build order; this sprint makes the
**user-facing experience logic** complete before Presentation wires the UI.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 05 | 15–21 Engineering Experience (coordinator, intent, context, composition, layout, navigation, search, memory) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0300 | Missing | **Implement** — Experience Coordinator |
| ENG-0301 | Partial | **Complete** — Engineering Context Engine |
| ENG-0302 | Partial | **Complete** — Intent Engine |
| ENG-0303 | Partial | **Complete** — Experience Engine |
| ENG-0304 | Partial | **Complete** — Personalization Engine |
| ENG-0305 | Partial | **Complete** — Adaptive Composition Engine (backend) |
| ENG-0306 | Missing | **Implement** — Layout Engine |
| ENG-0307 | Partial | **Complete** — Notification Engine |
| ENG-0308 | Partial | **Complete** — Workspace Memory |
| ENG-0309 | Partial | **Complete** — Workspace Navigation |
| ENG-0310 | Partial | **Complete** — Experience Search (backend API) |

**Excluded:** ENG-0311 Experience Analytics (Gen6 — Sprint 10+).

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `platform/composition.py` | AdaptiveComposition, ExperienceEngine hooks | ENG-0303, ENG-0305 |
| `platform/intent.py` | IntentClassifier partial | ENG-0302 |
| `platform/personalization.py`, `feedback.py` | Partial | ENG-0304 |
| `platform/tier_gate.py` | TierFeatureGate ✅ | ENG-0305 gate integration |
| `copilot/context/`, `intelligence/context/` | Partial context | ENG-0301 |
| `dashboard/notify_routes.py` | Partial notifications | ENG-0307 |
| `search/api.py` | Backend only; UI not wired | ENG-0310 backend complete |
| Face shell modes | Partial navigation | ENG-0309 backend contracts |
| — | Missing | ENG-0300 coordinator, ENG-0306 layout engine |

## Current Repository Status

- Experience coverage ~48%; coordinator and layout engine missing.
- Adaptive backend passes `test_2031_architecture_green.py`; frontend deferred to Sprint 5.
- Search: ⌘K local-only in shell; `search/api.py` exists.
- Decision actions local-only in UI (G-P1-12) — backend contracts this sprint.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0213 Reasoning Runtime | Sprint 3 |
| ENG-0206 Decision Intelligence | Sprint 3 |
| ENG-0100 Intelligence Coordinator | Sprint 2 |
| ENG-0004 Engineering Memory | Sprint 1 |

## Deliverables

1. `ExperienceCoordinator` — orchestrates intent, context, composition, layout.
2. Layout Engine — persona/tier-aware widget arrangement contracts.
3. Completed Intent + Context engines with reasoning-backed decisions.
4. Adaptive Composition backend — full tier matrix + reasoning decision queue API.
5. Workspace Memory continuity across sessions.
6. Navigation model — modes, deep links, workspace state contracts.
7. Experience Search API — backend ready for Presentation wire (Sprint 5).
8. Notification Engine — webhook + in-app notification contracts.
9. Decision action API — backend endpoints for UI actions (G-P1-12 backend).

## Acceptance Criteria

- [ ] `ExperienceCoordinator.compose()` drives adaptive workspace generation.
- [ ] Layout Engine produces layout spec consumed by Projection Builder.
- [ ] Intent classification integrated with ReasoningCoordinator.
- [ ] Workspace Memory persists across workspace reload.
- [ ] Experience Search API returns results (tested; UI wire in Sprint 5).
- [ ] Decision action API documented; no local-only decision bypass in contracts.
- [ ] `test_y33_experience_engine_green.py` extended for coordinator + layout.
- [ ] Experience layer coverage ≥ 80% in codebase status.

## Estimated Complexity

**High** — coordinator + new layout engine; cross-cuts reasoning and projections.

## Estimated Duration

**3–4 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Frontend impatience — wire before contracts ready | Strict sequencing; Sprint 5 owns UI wire |
| Layout engine over-customization | MVP: tier × persona matrix layouts only |
| Decision queue latency | Async reasoning with SSE progress (Sprint 5) |

## Exit Criteria

Experience Coordinator operational; Layout Engine produces specs; all ENG-0301–0310
backend complete; decision action API live; ready for Presentation wire.

## Next Sprint Dependencies

Sprint 5 requires ENG-0305 backend contracts, ENG-0306 layout specs, ENG-0310
search API, and ENG-0213 decision queue for UI integration.

---

# Sprint 5 — Presentation Platform

## Sprint Goal

Wire the 2031 frontend to `/v1/api/*`, consume SSE for continuous intelligence,
and complete Presentation coordinator and API parity — delivering the full
Face experience end-to-end.

## Purpose

The highest-visibility P0 gap (G-P0-06, G-P0-07): backend `v1_routes.py` exists
but React shell uses legacy `/api/workspace/view/*` only (V-03). Strong
presentation assets (65 widgets, CLI, MCP, SARIF) exist; this sprint connects
them to the adaptive experience without re-implementing closed capabilities.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 06 | 05–12 Presentation Platform (coordinator, projection, rendering, API, export) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0400 | Partial | **Complete** — Presentation Coordinator |
| ENG-0405 | Partial | **Complete** — Rendering Engine (2031 modes) |
| ENG-0406 | Partial | **Complete** — Export Engine |
| ENG-0407 | Partial | **Complete** — REST API parity + frontend wire |
| ENG-0409 | Partial | **Complete** — IDE Integration (VS Code + JetBrains stub) |
| ENG-0412 | Partial | **Complete** — GitHub PR Renderer |
| ENG-0414 | Partial | **Complete** — HTML/PDF Renderer (PDF baseline) |
| ENG-0305 | Partial | **Wire** — Adaptive Composition frontend (cross-layer) |
| ENG-0310 | Partial | **Wire** — Experience Search UI (cross-layer) |

**Excluded (implemented):** ENG-0401, ENG-0402, ENG-0403, ENG-0408, ENG-0410,
ENG-0411, ENG-0413.

**Deferred (Gen6+):** ENG-0404 Widget SDK, ENG-0415–0417 (Sprint 10+).

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `dashboard/web/src/lib/view-routes.ts` | Legacy BFF only | Route to `/v1/api/*` |
| `dashboard/web/src/lib/bff-fetch.ts` | Legacy fetch | v1 API client + SSE |
| `dashboard/server.py`, `api/v1_routes.py` | Backend exists, unused by React | ENG-0407 parity |
| `app/face_service.py` | Composition seam | ENG-0400 coordinator role |
| `platform/sse.py`, `realtime.py` | SSE exists; UI not subscribed | ENG-0305 SSE consumer |
| `projections/builder.py` | ✅ Implemented | Consume layout specs from ENG-0306 |
| `reports/html.py` | Partial PDF | ENG-0414 PDF baseline |
| `integrations/jetbrains/` | Stub | ENG-0409 completion |
| `copilot/integrations/` | Partial PR renderer | ENG-0412 |

## Current Repository Status

- Presentation ~68%; strongest user-facing assets already shipped (dashboard, CLI, MCP).
- Critical gap: frontend/backend contract mismatch (V-03).
- Import law: `test_layer_imports_green.py` **PASS** — must remain green.
- S10 RC tests exist for static modes; adaptive modes need wire tests.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0300 Experience Coordinator | Sprint 4 |
| ENG-0305 Adaptive Composition backend | Sprint 4 |
| ENG-0306 Layout Engine specs | Sprint 4 |
| ENG-0213 Reasoning Runtime | Sprint 3 |
| ENG-0402 Projection Builder (implemented) | ✅ |

## Deliverables

1. React shell wired to `/v1/api/*` — workspace, intelligence, adaptive views.
2. SSE subscription in web shell — continuous intelligence updates.
3. `PresentationCoordinator` — formal facade over FaceService + rendering.
4. Layout-aware rendering — Projection Builder consumes ENG-0306 specs.
5. Experience Search UI — ⌘K wired to `search/api.py`.
6. Decision action UI — backend API from Sprint 4 consumed in shell.
7. REST API parity checklist — all v1 routes covered by integration tests.
8. PDF export baseline for engineering reports.
9. 2031 architecture integration tests (frontend + backend).

## Acceptance Criteria

- [ ] `view-routes.ts` uses `/v1/api/*`; no legacy-only paths for 2031 modes.
- [ ] Web shell subscribes to SSE; live updates visible in adaptive mode.
- [ ] `test_2031_architecture_green.py` passes with frontend wire evidence.
- [ ] `test_layer_imports_green.py` remains **PASS** (import law).
- [ ] `test_face_s10_green.py` extended for adaptive mode wire.
- [ ] Presentation layer coverage ≥ 85% in codebase status.
- [ ] G-P0-06 and G-P0-07 marked closed in gap matrix.
- [ ] V-03 dependency violation closed.

## Estimated Complexity

**High** — full-stack integration; high visibility; regression risk on S10 RC.

## Estimated Duration

**3–4 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Breaking static modes (S10 RC) | Feature flag per mode; static path unchanged |
| SSE connection storms | Backoff, single subscription per workspace |
| API contract drift | Contract Plane schemas from Sprint 1 as source of truth |

## Exit Criteria

2031 frontend wire complete; SSE consumed; Presentation Coordinator live;
G-P0-06/07 closed; 2031 RC sign-off criteria met for presentation layer.

## Next Sprint Dependencies

Sprint 6 requires stable `/v1/api/*` for OS command routing and fleet hooks;
ENG-0407 API gateway handoff points.

---

# Sprint 6 — Engineering Operating System

## Sprint Goal

Implement the Engineering Operating System coordinator, Command Bus, Capability
Runtime, and complete partial runtime services — enabling autonomous engineering
execution with governance.

## Purpose

OS layer is ~42% with critical missing coordinators and buses (G-P1-04, G-P1-06,
G-P1-07). Jobs, fleet, and scheduler exist partially but lack unified orchestration.
This sprint makes the platform **operate itself** — the 2031/35 autonomous
engineering vision requires a real OS layer.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 07 | 00–13 Engineering OS (runtime, workflow, scheduler, jobs, agents, command bus, event bus, capability runtime) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0700 | Missing | **Implement** — Engineering OS Coordinator |
| ENG-0701 | Partial | **Complete** — Platform Runtime |
| ENG-0702 | Partial | **Complete** — Workflow Engine |
| ENG-0703 | Partial | **Complete** — Scheduler |
| ENG-0704 | Partial | **Complete** — Job Engine |
| ENG-0705 | Partial | **Complete** — Agent Runtime |
| ENG-0706 | Partial | **Complete** — Automation Engine |
| ENG-0707 | Partial | **Complete** — User Runtime |
| ENG-0708 | Partial | **Complete** — Tenant Runtime |
| ENG-0710 | Missing | **Implement** — Capability Runtime |
| ENG-0711 | Partial | **Complete** — Plugin Runtime |
| ENG-0712 | Missing | **Implement** — Command Bus |
| ENG-0713 | Partial | **Complete** — Event Bus (OS-level routing) |
| ENG-0714 | Partial | **Complete** — Feature Flags Runtime |
| ENG-0715 | Partial | **Complete** — System Configuration Manager |
| ENG-0716 | Partial | **Complete** — API Gateway Runtime |
| ENG-0718 | Partial | **Complete** — Background Services |
| ENG-0719 | Partial | **Complete** — Operations Manager |

**Deferred:** ENG-0709 Licensing Runtime (Sprint 7), ENG-0717 Cluster (Gen6),
ENG-0720 System Health (partial), ENG-0721 Upgrade Manager (Gen6).

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `app/job_orchestrator.py`, `platform/queue_backend.py` | Partial jobs | ENG-0704 |
| `fleet/scheduler.py` | Partial scheduler | ENG-0703 |
| `workflow/engine.py` | Partial | ENG-0702 |
| `autonomous/engine.py`, `copilot/kernel.py` | Partial agents | ENG-0705 |
| `fixes/autonomous.py`, `platform/scan_manager.py` | Partial automation | ENG-0706 |
| `trust/identity.py`, `store/tenant_router.py` | Partial | ENG-0707, ENG-0708 |
| `plugins/loader.py` | Partial | ENG-0711 + ENG-0710 integration |
| `platform/event_bus.py` | Outcome ingestion only | ENG-0713 OS router |
| — | Missing | ENG-0700, ENG-0710, ENG-0712 |
| `platform/slo_monitor.py` | Partial | ENG-0719 ops integration |

## Current Repository Status

- OS Coordinator, Command Bus, Capability Runtime: **missing** (P1).
- Three event buses without OS coordinator (V-04) — partial remediation Sprint 1, completion here.
- Jobs + fleet proven at scale (P6-5 fleet 2000 proof) — strong foundation.
- Feature flags, config, gateway: partial stubs.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0008 Capability Registry | Sprint 1 |
| ENG-0006 Event spine boundaries | Sprint 1 |
| ENG-0407 REST API / v1 routes | Sprint 5 |
| ENG-0213 Reasoning Runtime | Sprint 3 |
| ENG-0211 Reasoning Governance | Sprint 3 |

## Deliverables

1. `EngineeringOSCoordinator` — top-level OS entry point.
2. `CommandBus` — typed commands for scan, fix, deploy, fleet, copilot actions.
3. `CapabilityRuntime` — load and execute ENG-* capabilities via ENG-0008 registry.
4. OS Event Bus router — unifies outcome, scan SSE, Face events (V-04 closed).
5. Platform Runtime — health, startup, graceful shutdown orchestration.
6. Feature flags runtime — gate Gen6+/experimental paths (V-10).
7. API Gateway runtime — route external traffic to v1/command bus.
8. Background services — watch, materializer, scheduled scans.
9. Operations manager — SLO monitoring, incident hooks, runbooks integration.
10. Command Bus + Capability Runtime architecture tests.

## Acceptance Criteria

- [ ] `CommandBus.dispatch("scan.run")` executes via Job Engine with audit trail.
- [ ] `CapabilityRuntime.invoke("ENG-0704")` resolves and runs job capability.
- [ ] OS Event Bus routes events across all three prior buses without loss.
- [ ] Feature flags gate `intelligence/evolution/` and `autonomous/` paths (V-10).
- [ ] Agent Runtime respects Reasoning Governance approval gates.
- [ ] `test_autonomous_limits_p6_11.py` passes with OS coordinator seam.
- [ ] OS layer coverage ≥ 70% in codebase status.
- [ ] G-P1-04, G-P1-06, G-P1-07 closed.

## Estimated Complexity

**Very High** — new distributed orchestration primitives; fleet-scale implications.

## Estimated Duration

**4–5 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Command Bus becomes god-object | Typed command registry; capability delegation only |
| Event routing regression on watch/SSE | Adapter layer; incremental cutover with tests |
| Autonomous agent safety | Reasoning Governance + approval gates mandatory |

## Exit Criteria

OS Coordinator, Command Bus, Capability Runtime operational; event routing
unified; feature flags gating experimental paths; autonomous execution governed.

## Next Sprint Dependencies

Sprint 7 requires ENG-0712 for enterprise commands, ENG-0708 tenant runtime,
ENG-0716 API gateway for enterprise routes.

---

# Sprint 7 — Enterprise Platform

## Sprint Goal

Complete enterprise-grade organization, licensing, portfolio, and fleet
management — enabling multi-tenant production deployment at scale.

## Purpose

Enterprise layer is ~47% with missing coordinator, licensing, and portfolio (G-P1-05,
G-P1-08, G-P1-09, V-07). Fleet and compliance exist partially; this sprint
completes the **production enterprise surface** required for MVP freeze.

## VPAS Layers

| Part | Documents |
|------|-----------|
| Part 08 | 00 Enterprise Platform (organization, tenancy, identity, RBAC, compliance, licensing, fleet, portfolio, analytics, admin) |

## ENG-* Capabilities

| ID | Status | Sprint Action |
|----|--------|---------------|
| ENG-0800 | Missing | **Implement** — Enterprise Coordinator |
| ENG-0801 | Partial | **Complete** — Organization Management |
| ENG-0802 | Partial | **Complete** — Multi-Tenancy |
| ENG-0803 | Partial | **Complete** — Identity Management |
| ENG-0804 | Partial | **Complete** — RBAC Authorization |
| ENG-0805 | Partial | **Complete** — Enterprise Policy Engine |
| ENG-0806 | Partial | **Complete** — Compliance Management |
| ENG-0807 | Partial | **Complete** — Audit Platform |
| ENG-0808 | Missing | **Implement** — Licensing Platform |
| ENG-0810 | Partial | **Complete** — Plugin Marketplace |
| ENG-0811 | Partial | **Complete** — Fleet Management |
| ENG-0812 | Missing | **Implement** — Portfolio Management |
| ENG-0814 | Partial | **Complete** — Data Residency |
| ENG-0815 | Partial | **Complete** — Enterprise Administration |

**Deferred:** ENG-0809 Capability Packs (Gen6), ENG-0813 Enterprise Analytics (Gen6).

## Repository Modules

| Module | Current State | Target |
|--------|---------------|--------|
| `fabric/`, `intelligence/organization/` | Partial org | ENG-0801 |
| `store/tenant_router.py`, `saas/region_cells.py` | Partial tenancy | ENG-0802 |
| `trust/jwt_auth.py`, `trust/identity.py` | Partial identity | ENG-0803 |
| `trust/scopes.py`, `dashboard/enterprise.py` | Partial RBAC | ENG-0804 |
| `governance/`, `compliance/` | Partial | ENG-0805, ENG-0806 |
| `trust/audit.py`, copilot audit | Partial audit | ENG-0807 |
| `saas/control_plane.py` | Billing partial | ENG-0808 licensing |
| `ecosystem/marketplace.py` | Partial marketplace | ENG-0810 |
| `fleet/` | Fleet 1000/2000 proven | ENG-0811 completion |
| fleet materializer | Partial views | ENG-0812 portfolio |
| `store/residency.py` | Partial | ENG-0814 |

## Current Repository Status

- Enterprise Coordinator, Licensing, Portfolio: **missing**.
- Fleet implemented before Portfolio (V-07) — remediation target.
- FND2/FND3 tests pass for tenancy, JWT, GDPR, audit.
- SOC2 gap remediation evidence exists (P6-15).

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| ENG-0700 Engineering OS Coordinator | Sprint 6 |
| ENG-0712 Command Bus | Sprint 6 |
| ENG-0708 Tenant Runtime | Sprint 6 |
| ENG-0811 Fleet Management (partial) | ✅ |
| ENG-0008 Capability Registry | Sprint 1 |

## Deliverables

1. `EnterpriseCoordinator` — org, tenant, license, portfolio facade.
2. Licensing Platform — entitlement, metering, tier enforcement integration with ENG-0305.
3. Portfolio Management — multi-repo views on fleet materialized store.
4. Organization Management — VPAS-complete org model over fabric.
5. Enterprise Administration — admin console routes + RBAC policies.
6. Compliance + Audit — SOC2-ready audit trail for all enterprise commands.
7. Data Residency enforcement — region-aware store routing.
8. Marketplace enterprise gates — certified plugin publishing.
9. Enterprise integration tests (FND2, FND3, P6-10 extended).

## Acceptance Criteria

- [ ] `EnterpriseCoordinator` is entry for all enterprise operations.
- [ ] Licensing enforces tier gates consistent with `TierFeatureGate`.
- [ ] Portfolio views aggregate fleet materialized intelligence.
- [ ] RBAC denies unauthorized enterprise commands via Command Bus.
- [ ] Audit trail covers licensing, portfolio, and admin actions.
- [ ] V-07 closed — portfolio on fleet materializer.
- [ ] Enterprise layer coverage ≥ 75% in codebase status.
- [ ] G-P1-05, G-P1-08, G-P1-09 closed.

## Estimated Complexity

**High** — licensing + portfolio are new; compliance constraints strict.

## Estimated Duration

**4 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| Licensing complexity delays MVP | MVP: tier + seat metering only |
| Portfolio views at fleet scale | Leverage existing materializer; paginated views |
| Compliance regression | Extend existing FND3 tests; no new compliance shortcuts |

## Exit Criteria

Enterprise Coordinator live; licensing operational; portfolio views on fleet;
all P1 enterprise gaps closed; production enterprise routes audited.

## Next Sprint Dependencies

Sprint 8 requires all P0/P1 gaps closed; enterprise routes stable for MVP freeze.

---

# Sprint 8 — Venruk MVP Freeze

## Sprint Goal

Freeze the Venruk MVP platform — close all P0/P1 gaps, achieve ≥80% weighted
implementation coverage and ≥90% architecture compliance, and certify the
platform for product capability layering.

## Purpose

This is the **platform milestone freeze** — not a feature freeze for all time,
but a certified baseline where VPAS layers 01–08 are deployable, tested, and
compliance-verified. Product Capabilities (Sprint 9) build on this frozen platform.

## VPAS Layers

| Part | Scope |
|------|-------|
| Part 01–08 | Full platform verification |
| Implementation Program | Final audit refresh |

## ENG-* Capabilities

| Scope | Action |
|-------|--------|
| All P0 gaps (G-P0-01…08) | Verify **closed** |
| All P1 gaps (G-P1-01…12) | Verify **closed** |
| All coordinators (ENG-0000, 0100, 0201, 0300, 0400, 0700, 0800) | Integration test suite |
| Architecture compliance items | Remediate remaining 🟡 to ✅ where P0/P1 |

## Repository Modules

| Module | Action |
|--------|--------|
| `tests/architecture/` | Full green + new compliance tests |
| `tests/unit/` | Coverage gate for all coordinators |
| `docs/Venruk_VPAS/IMPLEMENTATION/02_IMPLEMENTATION/` | Refresh 01–07, 05 |
| `make test-gate` | Full pass |
| CI / `venruk review-pr` | Dogfood gate pass |

## Current Repository Status

- Target entry: ~80% implementation, ~90% compliance (from ~51%, ~74%).
- 8 P0 + 12 P1 gaps scheduled in Sprints 1–7.
- 10 implemented capabilities remain excluded from scope.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| Sprints 1–7 complete | All |
| All coordinators operational | Sprints 1–7 |
| 2031 frontend wire | Sprint 5 |

## Deliverables

1. Refreshed `05_CODEBASE_STATUS.md` — ≥80% weighted coverage.
2. Refreshed `07_ARCHITECTURE_COMPLIANCE.md` — ≥90% score.
3. Refreshed `02_GAP_MATRIX.md` — P0/P1 empty; P2/P3/P4 only remain.
4. MVP Certification Report — evidence bundle per layer.
5. Coordinator integration test suite — end-to-end platform path.
6. Architecture drift register — all V-01…V-10 closed or accepted.
7. `04_RELEASES/` MVP release criteria document.
8. Regression suite — 2031 arch, import law, NE gates, S10 RC, FND3, P6-10.

## Acceptance Criteria

- [ ] Weighted implementation coverage ≥ **80%**.
- [ ] Architecture compliance score ≥ **90%**.
- [ ] Zero open P0 gaps; zero open P1 gaps.
- [ ] All 7 layer coordinators have integration tests.
- [ ] `make test-gate` passes (1200+ tests).
- [ ] `venruk review-pr` dogfood gate passes on certification PR.
- [ ] 2031 RC sign-off criteria met (`FACE_FOUNDATION_2031_CLOSEOUT.md`).
- [ ] Import law green; no presentation → scanner imports.
- [ ] VPAS documents unchanged (frozen verification).

## Estimated Complexity

**Medium** — verification, gap closure, certification (minimal new features).

## Estimated Duration

**2–3 weeks**.

## Risks

| Risk | Mitigation |
|------|------------|
| P2 gaps mistaken for MVP blockers | Strict P0/P1-only closure criteria |
| Certification PR fails dogfood | Pre-flight `venruk review-pr` locally |
| Documentation drift from code | Repository evidence re-verification pass |

## Exit Criteria

MVP platform certified; P0/P1 gaps closed; compliance ≥90%; release criteria
documented; ready for Product Capability sprint.

## Next Sprint Dependencies

Sprint 9 requires frozen platform APIs, stable coordinators, and ENG-0008 registry
for product capability registration.

---

# Sprint 9 — Product Capabilities

## Sprint Goal

Deliver user-facing Product Capabilities (PC-01…PC-05) on top of the frozen VPAS
platform — transforming platform intelligence into differentiated user value.

## Purpose

Product Capabilities define **what users experience**; VPAS defines **how the
platform works**. This sprint builds the Venruk product layer without modifying
architecture — consuming coordinators, reasoning, experience, presentation, and OS
services from Sprints 1–8.

**Canonical detail plan:** `PRODUCT_CAPABILITIES/06_PRODUCT_IMPLEMENTATION_PLAN.md`
subdivides this sprint into phases 9.0–9.6. That document is authoritative for
per-capability ENG-* mappings, module reuse tables, and acceptance criteria; this
section is the master-plan summary.

## VPAS Layers

| Layer | Role |
|-------|------|
| Product Capabilities | PC-01…PC-05 + Developer Delight Engine (consumes VPAS) |
| Part 03–08 | Upstream services (read-only architecture) |

## Product Capabilities → VPAS Mapping

| Product ID | Product Capability | Spec | Consumes (ENG-* / VPAS) |
|------------|-------------------|------|-------------------------|
| PC-01 | Engineering Identity | `04_DEVELOPER_DELIGHT_ENGINE.md` §§45,60–65 | ENG-0004, 0101, 0109, 0114, 0209, 0304, 0406 |
| PC-02 | Engineering Voice Engine | `04_DEVELOPER_DELIGHT_ENGINE.md` Parts 1–5 | ENG-0107, 0110, 0111, 0206, 0209, 0210, 0302, 0304, 0406, 0414 |
| PC-03 | AI Fix Agent | `03_AI_FIX_AGENT.md` | ENG-0206, 0211, 0705, 0706, 0712, 0111, 0412 |
| PC-04 | Engineering Copilot | `04_ENGINEERING_COPILOT.md` | ENG-0100, 0110, 0111, 0201, 0210, 0301, 0310, 0408 |
| PC-05 | Enterprise Features | `05_ENTERPRISE_FEATURES.md` | ENG-0700, 0712, 0800–0815 |
| DDE | Developer Delight Engine (composition of PC-01 + PC-02) | `04_DEVELOPER_DELIGHT_ENGINE.md` | ENG-0210, 0211 (guardrails), 0304, 0805 |

**Rule:** PC-* capabilities SHALL NOT modify VPAS. They live in a **product layer**
(`src/venruk/product/`) that consumes coordinators and ENG-* services only. The
Developer Delight Engine is **not** a sixth platform capability — it is the delight
composition layer over PC-01 (Identity) and PC-02 (Voice).

## Product Layer Architecture (Non-VPAS)

```
Product Layer (PC-01…PC-05 + DDE)  →  src/venruk/product/
  ProductCapabilityRegistry (non-VPAS; separate from ENG-0008)
        │ consumes only
        ▼
VPAS Platform (frozen)  →  Coordinators · ENG-* · Contracts
```

### Product Import Law (enforced by architecture test)

| Allowed | Forbidden |
|---------|-----------|
| Import coordinators (`PlatformCoreCoordinator`, `ReasoningCoordinator`, …) | Direct `scanners/` import |
| Import `FaceService`, presentation v1 routes | Direct `pipeline/` / `stages/` import |
| Import `CommandBus`, `CapabilityRuntime`, `copilot/`, `fixes/`, `reports/` | Modify VPAS contracts |
| Register product routes via ENG-0407 / ENG-0400 | Add new ENG-* registry entries |

## Sprint 9 Phase Schedule (sub-divisions — not new sprints)

| Phase | Product Focus | Feature Flag |
|-------|---------------|--------------|
| 9.0 | Product layer scaffold + `ProductCapabilityRegistry` + import-law test | — |
| 9.1 | PC-01 Engineering Identity | `product.identity` |
| 9.2 | PC-02 Engineering Voice + DDE guardrail/runtime core | `product.voice` |
| 9.3 | PC-04 Engineering Copilot | `product.copilot` |
| 9.4 | PC-03 AI Fix Agent | `product.fix_agent` |
| 9.5 | PC-05 Enterprise Features packaging | `product.enterprise` |
| 9.6 | DDE delight modules + cross-product enrichment | `product.delight` |

## Repository Modules

| Module | Product | Action |
|--------|---------|--------|
| `intelligence/fingerprint.py`, `intelligence/memory/identity.py` | PC-01 | Compose via facade (reuse) |
| `reports/`, `ai/router.py`, `reasoning/explainability.py` | PC-02 / DDE | Narrative composition (reuse) |
| `copilot/kernel.py` | PC-04 | Elevate to product facade |
| `fixes/autonomous.py`, `autonomous/engine.py` | PC-03 | Product-grade fix agent with governance |
| `enterprise/coordinator.py` | PC-05 | Package via product facade |
| New: `product/` | All PC + DDE | Non-VPAS product layer + registry |

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| Sprint 8 MVP Freeze | Sprint 8 |
| ENG-0700 OS + ENG-0712 Command Bus | Sprint 6 |
| ENG-0201 Reasoning Coordinator + ENG-0210/0211 | Sprint 3 |
| ENG-0800 Enterprise Coordinator | Sprint 7 |
| ENG-0408 MCP (implemented) | ✅ |

## Deliverables

1. **Phase 9.0** — `src/venruk/product/` package, `ProductCapabilityRegistry` (non-VPAS), feature-flag gate, product import-law architecture test.
2. **PC-01 Engineering Identity** — fingerprint/DNA card, achievements, shareable identity export.
3. **PC-02 Engineering Voice Engine** — narratives, executive summaries, stories; DDE **Guardrail pipeline** (§67) + **LLM Formatter** (§69).
4. **PC-03 AI Fix Agent** — recommend → generate → validate → apply via Command Bus with mandatory governance gate.
5. **PC-04 Engineering Copilot** — conversational assistance grounded in memory + reasoning.
6. **PC-05 Enterprise Features** — packaged enterprise workflows on Enterprise Coordinator.
7. **DDE** — roast/compliment/wrapped/story/achievement/share engines respecting Engineering Truth Principle (§66), Safety Rules (§68), enterprise policy (§72).
8. Product acceptance tests + CLI entry points per capability.

## Acceptance Criteria

- [ ] Each PC-* / DDE maps only to existing ENG-* (no new VPAS capabilities).
- [ ] `ProductCapabilityRegistry` is separate from ENG-0008; product modules feature-flagged.
- [ ] Product modules do not import `scanners/`, `pipeline/`, or `stages/` (import-law test green).
- [ ] PC-03 fix agent requires Reasoning Governance (ENG-0211) approval before apply.
- [ ] PC-04 copilot grounds responses via ReasoningCoordinator with evidence citations.
- [ ] PC-05 enterprise features route through Enterprise Coordinator (ENG-0800) exclusively.
- [ ] DDE Guardrail pipeline (§67) enforced — no experience bypasses evidence→safety validation.
- [ ] DDE never mocks individuals; humor targets code/architecture/habits only (§68).
- [ ] Enterprise policy can disable humor/roast/share/wrapped (§72).
- [ ] Every product capability independently deployable via feature flag.

## Estimated Complexity

**High** — product packaging + delight composition across six phases.

## Estimated Duration

**4–6 weeks** (phases 9.0–9.6 per `06_PRODUCT_IMPLEMENTATION_PLAN.md`).

## Risks

| Risk | Mitigation |
|------|------------|
| Product features leak into VPAS layers | Product import-law architecture test |
| AI Fix Agent safety | Mandatory ENG-0211 governance gate; human-in-the-loop default |
| DDE humor violates policy / mocks people | Guardrail pipeline + enterprise policy toggles (§67, §68, §72) |
| LLM hallucination in narratives | LLM Formatter preserves facts; explainability citations mandatory (§66, §69) |
| Scope creep into Gen6 (voice narration, memes video) | PC catalog v1.0 scope; §80 items → Sprint 10+ |

## Exit Criteria

All five Product Capabilities + DDE shipped on frozen platform; product registry
operational; product import law green; user-facing MVP complete.

## Next Sprint Dependencies

Sprint 10+ begins Gen6+ platform features and Future Evolution program.

---

# Sprint 10+ — Future Evolution

## Sprint Goal

Execute the Gen6–Gen10 roadmap — Future Evolution capabilities, advanced
presentation surfaces, and autonomous engineering evolution — without destabilizing
the frozen MVP platform.

## Purpose

Part 09 Future Evolution and Gen6+ registry capabilities are **missing by design**
until the MVP platform is certified. This ongoing program delivers the 2035
vision: Engineering Genome, Digital Twin, autonomous evolution, and multi-surface
presentation.

## VPAS Layers

| Part | Scope |
|------|-------|
| Part 09 | Future Evolution (Gen10+) |
| Part 06 | Gen6–Gen8 presentation surfaces |
| Part 05 | Gen6 experience analytics |
| Part 07 | Gen6 cluster, upgrade manager |
| Part 08 | Gen6 capability packs, enterprise analytics |

## ENG-* Capabilities

### Part 09 — Future Evolution (P4 — all missing)

| ID | Capability | Target Generation |
|----|------------|-------------------|
| ENG-0900 | Engineering Genome | Gen10 |
| ENG-0901 | Engineering Digital Twin | Gen10 |
| ENG-0902 | Knowledge Commons | Gen10 |
| ENG-0903 | Autonomous Engineering | Gen10 |
| ENG-0904 | Federated Engineering | Gen10 |
| ENG-0905 | Engineering Civilization | Gen10 |
| ENG-0906 | Evolution Runtime | Gen10 |
| ENG-0907 | Genome Registry | Gen10 |

### Gen6–Gen8 Deferred from MVP Sprints

| ID | Capability | Generation |
|----|------------|------------|
| ENG-0404 | Widget SDK | Gen6 |
| ENG-0311 | Experience Analytics | Gen6 |
| ENG-0409 | IDE Integration (full) | Gen6 |
| ENG-0717 | Cluster Runtime | Gen6 |
| ENG-0721 | Upgrade Manager | Gen6 |
| ENG-0809 | Capability Packs | Gen6 |
| ENG-0813 | Enterprise Analytics | Gen6 |
| ENG-0415 | Slack/Teams Renderer | Gen7 |
| ENG-0416 | Wallboard Renderer | Gen7 |
| ENG-0417 | Mobile Renderer | Gen8 |

### P2 Remaining from Gap Matrix (interleaved by generation)

ENG-0004 full Gen5 memory, ENG-0106 delivery, ENG-0414 PDF full, ENG-0714–0718,
ENG-0719 ops — scheduled into Gen5/Gen6 sub-sprints as capacity allows.

## Repository Modules

| Module | Notes |
|--------|-------|
| `intelligence/evolution/` | Currently stub — gate behind ENG-0714 flags |
| `autonomous/` | CLI-only — integrate via Gen10 program |
| `integrations/jetbrains/` | Gen6 IDE completion |
| New Gen10 modules | TBD per Part 09 roadmap |

## Current Repository Status

- Part 09: ~8% (stub only).
- Gen6+ capabilities explicitly excluded from Sprints 1–9.
- Feature flags runtime (Sprint 6) gates experimental paths.

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| Sprint 8 MVP Freeze | Sprint 8 |
| Sprint 9 Product Capabilities | Sprint 9 |
| ENG-0714 Feature Flags | Sprint 6 |
| ENG-0900+ architecture (VPAS Part 09 frozen) | ✅ |

## Deliverables (Program — not single sprint)

1. Gen6 sub-sprint: Widget SDK, Experience Analytics, Cluster Runtime, Capability Packs.
2. Gen7 sub-sprint: Slack/Teams, Wallboard renderers.
3. Gen8 sub-sprint: Mobile renderer.
4. Gen10 program: Engineering Genome, Digital Twin, Knowledge Commons.
5. Autonomous Engineering runtime with federated governance.
6. Each sub-sprint produces its own release in `04_RELEASES/`.

## Acceptance Criteria

- [ ] No Gen10 code in production path without feature flag + Gen10 sign-off.
- [ ] Each ENG-09xx capability has VPAS Part 09 doc traceability.
- [ ] Gen6+ features do not break MVP regression suite.
- [ ] Import law remains green across all generations.
- [ ] Future Evolution progress tracked in `02_GAP_MATRIX.md` P4 section.

## Estimated Complexity

**Very High** (multi-year program).

## Estimated Duration

**Sprint 10+ ongoing** — Gen6: 3–4 months; Gen7–Gen8: 2–3 months each; Gen10: program.

## Risks

| Risk | Mitigation |
|------|------------|
| Future code destabilizes MVP | Strict feature flags; separate release trains |
| Gen10 scope undefined in code | VPAS Part 09 docs are architecture authority |
| Autonomous engineering safety | Reasoning Governance + human oversight mandatory |

## Exit Criteria

Per sub-sprint — generation-specific release criteria in `04_RELEASES/`.

## Next Sprint Dependencies

Each Gen sub-sprint depends on prior generation release certification.

**Sprint 11** — Platform Maturity & Zero-Debt Completion (see below).

---

# Sprint 11 — Platform Maturity & Zero-Debt Completion

## Sprint Goal

Close every open partial and missing capability in VPAS Parts 01–08 — catalog
sync, ENG-0709 Licensing Runtime, ENG-0721 Upgrade Manager, full Gen5 (P2)
depth, and Gen6–Gen8 promotion to `implemented` — reaching **≥92% canonical
ENG depth** (excluding Gen10) with zero catalog drift and zero known design debt.

**Execution record:** `03_SPRINTS/SPRINT_11_PLATFORM_MATURITY.md`

## Purpose

Sprints 0–10 delivered MVP binding (module + coordinator + test). Sprint 11
delivers **VPAS production depth** — the same quality bar as the pre-Sprint 9
alignment pass, but promoting every in-scope ENG-* to `implemented` with Part-doc
acceptance criteria, not cosmetic status changes.

## VPAS Layers

| Part | Scope |
|------|-------|
| Part 02 | Platform Core — 8 partials → implemented |
| Part 03 | Platform Intelligence — 15 partials + Knowledge Graph/DNA/Topology |
| Part 04 | Engineering Reasoning — 13 partials → implemented |
| Part 05 | Engineering Experience — 12 partials → implemented |
| Part 06 | Presentation — 11 partials + REST/PDF depth |
| Part 07 | Engineering OS — 6 missing + 16 partials |
| Part 08 | Enterprise — 3 missing + 13 partials |

**Excluded:** ENG-0900–0907 (Gen10 program); ENG-0904 federated learning deferred.

## ENG-* Capabilities (Sprint 11 scope)

### Phase 11.0 — Catalog Integrity (7 false missing)

ENG-0700, ENG-0710, ENG-0712, ENG-0714, ENG-0800, ENG-0808, ENG-0812 — sync
static catalog to runtime coordinator registrations.

### Phase 11.1 — Missing Bindings

| ID | Capability |
|----|------------|
| ENG-0709 | Licensing Runtime |
| ENG-0721 | Upgrade Manager |

### Phase 11.2–11.8 — P2 Gen5 Depth + Partial Promotion

All G-P2-* items from `02_GAP_MATRIX.md` plus every remaining `partial` in
Parts 02–08. Key P2 anchors: ENG-0004, ENG-0106, ENG-0109, ENG-0306, ENG-0310,
ENG-0407, ENG-0414, ENG-0714–0719, ENG-0813.

### Phase 11.9 — Architecture Debt

ADR-025 deferral closure (ADR-026), `venruk.policy` shim removal, reasoning
graph boundary (ENG-0205), presentation coordinator-only render path.

## Repository Modules

| Module | Action |
|--------|--------|
| `platform/eng_capability_catalog.py` | Fix 7 false missing; SSOT sync |
| `engineering_os/licensing_runtime.py` | New — ENG-0709 |
| `engineering_os/upgrade_manager.py` | New — ENG-0721 |
| `reasoning/graph.py` | New — ENG-0205 canonical (migrate from intelligence) |
| `intelligence/knowledge_graph.py`, `dna.py`, `topology.py` | P2 depth |
| Per-layer production gate tests | `test_part{NN}_*_production_green.py` |

## Dependencies

| Prerequisite | Sprint |
|--------------|--------|
| Sprint 8 MVP Freeze | Sprint 8 |
| Sprint 9 Product Capabilities | Sprint 9 |
| Sprint 10+ Gen6–Gen8 slices | Sprint 10 |
| ENG-0714 Feature Flags | Sprint 6 |
| ENG-0808 Licensing Platform | Sprint 7 |

## Deliverables

1. Phase 11.0: Catalog sync + `test_catalog_runtime_sync_green.py`.
2. Phase 11.1: ENG-0709 + ENG-0721 modules + tests.
3. Phases 11.2–11.8: Per-layer production depth (10 phase gates).
4. Phase 11.9: Architecture debt closure + ADR-026.
5. Phase 11.10: Maturity certification + `MATURITY_RELEASE_CRITERIA.md`.

## Acceptance Criteria

- [ ] Canonical ENG depth ≥ **92%** excluding Gen10.
- [ ] Static catalog depth = runtime registry depth (zero drift).
- [ ] P0 = 0, P1 = 0, P2 = 0, P3 = 0.
- [ ] Every in-scope ENG-* at `implemented` with VPAS Part acceptance evidence.
- [ ] Import law + MVP regression suites remain green.
- [ ] No open ADR-025 deferrals for Parts 01–08.

## Estimated Complexity

**Very High** — 88 partial promotions + 2 new modules + architecture debt closure.

## Estimated Duration

**8–12 weeks** (ten phases, single sprint).

## Risks

| Risk | Mitigation |
|------|------------|
| Scope explosion | Strict per-phase gates; no overlap until prior gate PASS |
| Catalog drift recurrence | Permanent CI sync test |
| Licensing dual-plane confusion | Shared contract; distinct OS/Enterprise modules |
| Upgrade data loss | Mandatory pre-upgrade snapshot + rollback tests |

## Exit Criteria

`test_sprint11_maturity_green.py` PASS; `PROGRAM_COMPLETION_STATUS.md` depth
≥92%; gap matrix P2/P3 = 0; ADR-026 ratified.

## Next Sprint Dependencies

**Gen10 program** (ENG-0900–0907) — separate charter after Sprint 11 sign-off.

---

# Cross-Sprint Dependency Matrix

| Sprint | Hard Prerequisites | Soft Prerequisites |
|--------|-------------------|---------------------|
| 0 | VPAS frozen | Audit artifacts 01–07 |
| 1 | Sprint 0 | — |
| 2 | ENG-0008, ENG-0007 (Sprint 1) | ENG-0000 |
| 3 | ENG-0100 (Sprint 2) | ENG-0008 |
| 4 | ENG-0213, ENG-0206 (Sprint 3) | ENG-0100 |
| 5 | ENG-0300, ENG-0305, ENG-0306 (Sprint 4) | ENG-0213 |
| 6 | ENG-0407 wire (Sprint 5) | ENG-0008, ENG-0211 |
| 7 | ENG-0700, ENG-0712 (Sprint 6) | ENG-0811 partial |
| 8 | Sprints 1–7 | — |
| 9 | Sprint 8 MVP freeze | All coordinators |
| 10+ | Sprint 8–9 | ENG-0714 feature flags |
| 11 | Sprint 10+ Gen6–Gen8 | All Parts 01–08 partials |

---

# Gap Matrix → Sprint Assignment

| Gap ID | Description | Assigned Sprint |
|--------|-------------|-----------------|
| G-P0-01 | Capability Registry runtime | Sprint 1 |
| G-P0-02 | Contract Plane completeness | Sprint 1 |
| G-P0-03 | Unified event spine | Sprint 1 + 6 |
| G-P0-04 | Reasoning consolidation | Sprint 3 |
| G-P0-05 | Reasoning Coordinator + Runtime | Sprint 3 |
| G-P0-06 | 2031 frontend wire | Sprint 5 |
| G-P0-07 | SSE consumer in web shell | Sprint 5 |
| G-P0-08 | Registry defect Reasoning | Sprint 0 |
| G-P1-01 | Platform Core Coordinator | Sprint 1 |
| G-P1-02 | Experience Coordinator | Sprint 4 |
| G-P1-03 | Presentation Coordinator | Sprint 5 |
| G-P1-04 | Engineering OS Coordinator | Sprint 6 |
| G-P1-05 | Enterprise Coordinator | Sprint 7 |
| G-P1-06 | Capability Runtime | Sprint 6 |
| G-P1-07 | Command Bus | Sprint 6 |
| G-P1-08 | Licensing Platform | Sprint 7 |
| G-P1-09 | Portfolio Management | Sprint 7 |
| G-P1-10 | Scenario Engine | Sprint 3 |
| G-P1-11 | Capability Intelligence | Sprint 2 |
| G-P1-12 | Decision actions → backend | Sprint 4 + 5 |
| G-P2-* | Gen5 completion items | **Sprint 11** |
| G-P3-* | Gen6–Gen8 depth + ENG-0721 | **Sprint 11** |
| G-P4-* | Future Evolution | Gen10 program (post-Sprint 11) |

---

# Timeline Summary

| Sprint | Duration | Cumulative |
|--------|----------|------------|
| 0 — Repository Alignment | 1 week | 1 week |
| 1 — Platform Core | 3–4 weeks | 5 weeks |
| 2 — Platform Intelligence | 4 weeks | 9 weeks |
| 3 — Engineering Reasoning | 4–5 weeks | 14 weeks |
| 4 — Engineering Experience | 3–4 weeks | 18 weeks |
| 5 — Presentation Platform | 3–4 weeks | 22 weeks |
| 6 — Engineering OS | 4–5 weeks | 27 weeks |
| 7 — Enterprise Platform | 4 weeks | 31 weeks |
| 8 — MVP Freeze | 2–3 weeks | 34 weeks |
| 9 — Product Capabilities | 4–6 weeks | 40 weeks |
| 10+ — Future Evolution (Gen6–Gen8) | 6–8 weeks | 46 weeks |
| 11 — Platform Maturity & Zero-Debt | 8–12 weeks | 58 weeks |

**Estimated MVP platform (Sprint 8):** ~8 months  
**Estimated user-facing MVP (Sprint 9):** ~10 months

---

# Progress Tracking

## Per-Sprint Update Protocol

After each sprint, Cursor SHALL update **only** implementation artifacts:

1. `01_IMPLEMENTATION_MATRIX.md` — status columns
2. `02_GAP_MATRIX.md` — close gaps with evidence
3. `05_CODEBASE_STATUS.md` — layer coverage percentages
4. `07_ARCHITECTURE_COMPLIANCE.md` — compliance scorecard
5. `03_SPRINTS/` — sprint execution record
6. `04_MODULE_MAPPING.md` — new module paths

## Sprint Completion Checklist

- [ ] All sprint ENG-* capabilities verified against repository
- [ ] Acceptance criteria checked with test/route evidence
- [ ] No completed capability re-scheduled
- [ ] VPAS documents unchanged
- [ ] `make test-gate` passes
- [ ] Exit criteria met before next sprint kickoff

---

# Final Validation

| Validation Rule | Status |
|-----------------|--------|
| Every sprint follows VPAS Build Order | ✅ Foundation → Core → Intelligence → Reasoning → Experience → Presentation → OS → Enterprise → Product → Future |
| Every capability maps to ENG-* identifier | ✅ 103 registry + 13 ENG-02xx Reasoning (Sprint 0) |
| Every capability exists in Capability Registry or VPAS Part 04 | ✅ |
| Every dependency respected | ✅ Cross-Sprint Dependency Matrix |
| No completed capability scheduled again | ✅ Closed Capabilities section |
| Every sprint produces deployable milestone | ✅ Per-sprint Deliverables |
| Roadmap aligned with frozen VPAS | ✅ No architecture modifications |
| Product Capabilities map to existing VPAS capabilities | ✅ PC-01…PC-05 mapping table |
| Product Capabilities consume VPAS; do not modify architecture | ✅ Sprint 9 rules |
| Repository evidence prioritized over assumptions | ✅ All statuses from 05_CODEBASE_STATUS audit |
| VPAS authoritative on conflicts | ✅ Planning Rules §7 |

---

# Document Control

| Field | Value |
|-------|-------|
| Created | 2026-07-05 |
| Source artifacts | 00_BUILD_ORDER, 01_MATRIX, 02_GAP, 03_DEP, 05_STATUS, 07_COMPLIANCE, 10_AUDIT, PRODUCT_CATALOG |
| Next review | After Sprint 0 exit |
| Modification policy | Implementation program only — VPAS frozen |

---

*This document is the canonical engineering execution roadmap for Venruk.
Architecture is frozen in VPAS. Implementation adapts to architecture.
The repository is the source of implementation truth. Cursor executes
this plan sprint by sprint.*

==============================================================================