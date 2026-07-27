# Venruk Full-Stack Architectural Workflow — v9 + v2

**Date:** 2026-07-05  
**Scope:** VPAS Parts 01–08 + Sprint 9 Product Layer + DDE + Event Spine  
**Predecessor:** `image/version8_e2e_data_event_flow/` (pipeline-centric v8)

---

## Which diagram to use

| Version | File | Best for |
|---------|------|----------|
| **v4 (recommended)** | `full_stack_architectural_workflow_v4.mmd` | **Refined architecture** — Engineering Session, Understanding, Contract Plane, canonical colors |
| v4 viewer | `full_stack_architectural_workflow.html` | Interactive 5-tab viewer (Architecture · Data · Dependency · Event · Control) |
| **v3** | `full_stack_architectural_workflow_v3.mmd` | Previous professional view (superseded by v4) |
| Diagram | File |
|---------|------|
| Data pipeline v2 | `data_pipeline_flow_v2.mmd` |
| Dependency order | `dependency_order.mmd` |
| Data pipeline v1 | `data_pipeline_flow.mmd` (legacy) |
| v2 (internal) | `full_stack_architectural_workflow_v2.mmd` | Engineering audit — module paths (not for stakeholder decks) |
| Guide | `ARCHITECTURE_EXPLAINED.md` | Prose explanation of every layer |

**Open v3:** `full_stack_architectural_workflow_v3.html` — hover labeled arrows for connection details.

### v2 vs v3

| v2 (avoid for presentations) | v3 (professional) |
|------------------------------|-------------------|
| `ENG-0100`, `ENG-0712` IDs | Intelligence Orchestrator, Command Bus |
| `v1_routes.py`, `core_coordinator.py` | API Gateway, Platform Orchestrator |
| `PART 06 · Sprint 9` | Experience Surfaces, Product Capabilities |
| Implementation audit language | Stakeholder-ready architecture language |

---

## How to read the master diagram

Three flow types are intentionally distinct:

### 1. Control flow (thick purple `==>`)

**Who orchestrates what.** All production paths SHOULD enter through
`PlatformCoreCoordinator` (ENG-0000), which delegates to layer coordinators:

```
PlatformCoreCoordinator
  ├── FoundationCoordinator     (Part 01 — trust, audit, residency)
  ├── IntelligenceCoordinator   (ENG-0100)
  ├── ReasoningCoordinator      (ENG-0201)
  ├── ExperienceCoordinator     (ENG-0300)
  ├── PresentationCoordinator   (ENG-0400)
  ├── EngineeringOSCoordinator  (ENG-0700 → CommandBus ENG-0712)
  └── EnterpriseCoordinator     (ENG-0800 → Licensing ENG-0808)
```

OS commands: `core.operate("scan.run")` → `EngineeringOSCoordinator.dispatch()` → `CommandBus`.  
Enterprise: `core.manage_enterprise()` → `EnterpriseCoordinator` → license gate → `CapabilityRuntime`.

### 2. Data flow (solid arrows)

**Immutable engineering facts moving downstream.** Never skips persistence:

```
CLI/CI → 6-Stage Pipeline → ScanResult → SnapshotStore
  → EngineeringWorkspace → IntelligenceBundle → ReasoningResult
  → ExperienceComposeResult → ProjectionBuilder → ViewDTO → Surfaces
```

Key rule: projections are **rebuilt from snapshot**, not live-recomputed on every page view.

### 3. Event flow (dashed arrows)

**Invalidation, streaming, and operational telemetry.** Three buses — never merged:

| Bus | Module | Purpose |
|-----|--------|---------|
| FaceEventBus | `contracts/event_bus.py` | Cache invalidation on snapshot/intel/projection |
| ScanSSE | `platform/sse.py` | Live scan progress + workspace patch stream |
| OutcomeEventBus | `platform/event_bus.py` | Fleet jobs, billing, analytics outcomes |

Routing: `OSEventRouter` (ENG-0713) → `EventSpineRouter` (ENG-0006) → correct bus.

---

## VPAS layer map

| Part | Layer | Coordinator | Primary module |
|------|-------|-------------|----------------|
| 01 | Foundation | `FoundationCoordinator` | `foundation/coordinator.py` |
| 02 | Platform Core | `PlatformCoreCoordinator` | `app/core_coordinator.py` |
| 03 | Intelligence | `IntelligenceCoordinator` | `intelligence/coordinator.py` |
| 04 | Reasoning | `ReasoningCoordinator` | `reasoning/coordinator.py` |
| 05 | Experience | `ExperienceCoordinator` | `experience/coordinator.py` |
| 06 | Presentation | `PresentationCoordinator` | `presentation/coordinator.py` |
| 07 | Engineering OS | `EngineeringOSCoordinator` | `engineering_os/coordinator.py` |
| 08 | Enterprise | `EnterpriseCoordinator` | `enterprise/coordinator.py` |
| — | Product (Sprint 9) | `ProductCapabilityRegistry` | `product/` (non-VPAS) |

---

## v8 → v9 changes

| v8 | v9 |
|----|-----|
| Pipeline-centric only | Full VPAS layer stack |
| No coordinator chain | 7-coordinator control plane explicit |
| Single event style | Three-bus event spine + OS router |
| No enterprise/OS | CommandBus + Licensing + CapabilityRuntime |
| No product layer | Sprint 9 PC-01…PC-05 + DDE |
| Data + event only | Data + event + **control** flows |

---

## Render locally

**Interactive viewer (recommended):** open `full_stack_architectural_workflow.html` in a browser.
Five tabs: Architecture · Data Flow · Dependency · Event Spine · Control Flow. Zoom/pan + SVG download.

Regenerate HTML after editing `.mmd` files:

```bash
python3 image/new_version/generate_html_viewer.py
```

**Static SVG/PNG** (requires Chrome for mermaid-cli):

```bash
npx puppeteer browsers install chrome-headless-shell   # one-time
cd image/new_version
mmdc -i full_stack_architectural_workflow.mmd -o full_stack_architectural_workflow.svg -b transparent
mmdc -i full_stack_architectural_workflow.mmd -o full_stack_architectural_workflow.png -b white -w 3200
```

---

## Architecture authority

- VPAS spec: `docs/Venruk_VPAS/PART_01_FOUNDATION/01_PLATFORM_ARCHITECTURE_SPECIFICATION.md`
- Event spine: `docs/Venruk_VPAS/IMPLEMENTATION/02_IMPLEMENTATION/EVENT_SPINE_SPECIFICATION.md`
- Sprint 11 plan: `docs/Venruk_VPAS/IMPLEMENTATION/03_SPRINTS/SPRINT_11_PLATFORM_MATURITY.md`
