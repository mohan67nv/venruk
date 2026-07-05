# Venruk Full-Stack Architecture — Explained (v2)

**Date:** 2026-07-05  
**Diagrams:** `image/new_version/full_stack_architectural_workflow_v2.mmd` (+ supplements)  
**Authority:** VPAS frozen architecture · repository-verified modules

This guide explains **every VPAS part**, how **data**, **events**, and **control** move through Venruk, and how the **Product layer** (including **DDE**) sits on top without changing architecture.

---

## The one sentence model

Venruk **ingests** engineering facts (scan pipeline), **persists** them immutably (snapshot store), **understands** them (15 intelligence domains), **reasons** about them (decision/prediction engines), **composes** personalized experience (layout + widgets), **renders** to any surface (web/CLI/IDE/SARIF/Slack), and **operates** the platform (OS command bus + enterprise licensing) — all through **one control hub**: `PlatformCoreCoordinator`.

---

## Three flow types (read every diagram with this lens)

| Flow | Arrow style | Meaning | Example |
|------|-------------|---------|---------|
| **DATA** | Solid `→` | Immutable engineering facts, DTOs, snapshots flowing downstream | `ScanResult` → `EngineeringWorkspace` → `IntelligenceBundle` → `ViewDTO` |
| **EVENT** | Dashed `-.->` | Invalidation, streaming, audit, outcomes — not the primary read path | `SnapshotPersisted` → cache invalidation; SSE workspace patches |
| **CONTROL** | Thick `==>` | Who dispatches whom — coordinator chain, commands, governance gates | `v1 API` ⇒ `PlatformCoreCoordinator` ⇒ `ReasoningCoordinator` |

**Golden rule:** Data flows **inward → outward** (compute → persist → intelligence → reasoning → experience → presentation). Control always goes **through coordinators**. Events trigger **invalidation and telemetry**, not full recompute on every page view.

---

## Part 01 — Foundation (cross-cutting)

**Coordinator:** `FoundationCoordinator` via `core.foundation`  
**Module:** `foundation/coordinator.py`

Foundation is not a product feature — it is the **trust, compliance, observability, and residency** fabric every other part uses.

| Concern | What it does | Key modules |
|---------|--------------|-------------|
| **Trust / RBAC** | `authorize(identity, scope)` — scopes from roles | `trust/identity.py`, `trust/scopes.py` |
| **Audit** | Append-only audit tail for compliance | `trust/audit.py` |
| **Observability** | Platform SLO health snapshot | `platform/slo_monitor.py` |
| **Data residency** | Tenant region resolution | `store/residency.py` |
| **Compliance export** | Schema for regulated exports | `compliance/` |

**Control flow:** Every enterprise and OS operation checks foundation concerns before mutating state.  
**Event flow:** Audit events append to JSONL stores on command dispatch and enterprise operations.

---

## Part 02 — Platform Core

**Coordinator:** `PlatformCoreCoordinator` (ENG-0000)  
**Hub module:** `app/core_coordinator.py`

Platform Core is the **engineering foundation** — everything else assumes these capabilities exist.

### Registries (metadata + binding)

| ENG ID | Capability | Module | Role |
|--------|------------|--------|------|
| ENG-0008 | Capability Registry | `platform/eng_capability_registry.py` | 116 ENG-* IDs, static + runtime sync |
| ENG-0009 | Plugin Registry | `plugins/platform_registry.py` | Signed plugins, versions |
| ENG-00010 | Scanner Registry | `scanners/registry.py` | Formal scanner API, pipeline sync |
| ENG-0011 | Platform Policies | `governance/` | PolicyRegistry, NL policies |

### Compute Plane — 6-stage pipeline (ENG-0001)

```
Discovery → Scanners → Correlation → Graph → Enrichment → Risk → ScanResult
```

| Stage | Module | What happens |
|-------|--------|--------------|
| S1 Discovery | `stages/discovery.py` | File filtering, globbing, scope |
| S2 Scanners | `stages/scanning.py` | SAST, secrets, quality, deps, IaC, Docker, K8s, architecture, external (Semgrep/Trivy/Gitleaks) |
| S3 Correlation | `stages/correlation.py` | Finding clustering, de-duplication |
| S4 Graph | `stages/graph.py` | Dependency graph, reachability |
| S5 Enrichment | `stages/enrichment.py` | CWE, CVSS, threat intel |
| S6 Risk | `stages/risk.py` | ScoreCard, final `ScanResult` |

**Data flow:** Pipeline output serializes to `FilesystemStore` → `SnapshotStore` (content_hash, schema_version).  
**Event flow:** `ScanCompleted` → `OSEventRouter`; stage ticks → `ScanSSE`.

### Core services

| ENG ID | Service | Seam on PCC |
|--------|---------|-------------|
| ENG-0003 | `WorkspaceService` | `build_workspace()` |
| ENG-0004 | `EngineeringMemoryService` | `record_memory_session()` |
| ENG-0005 | `SnapshotStore` | `snapshot_store()` |
| ENG-0006 | `EventSpineRouter` | `publish_face_event()` |
| ENG-0007 | Contract Plane | schemas, ScanReport, DTOs |

**Workspace build:** Reads latest snapshot → builds `EngineeringWorkspace` (canonical domain object for all upper layers).

---

## Part 03 — Platform Intelligence (15 domains)

**Coordinator:** `IntelligenceCoordinator` (ENG-0100)  
**Entry:** `derive_intelligence(workspace)` → `IntelligenceBundle`

### All 15 intelligence domains (listed explicitly)

Each domain has a dedicated deriver in `intelligence/domains/`:

| ENG ID | Domain | Module / source |
|--------|--------|-----------------|
| **ENG-0101** | Repository Intelligence | `intelligence/services/repository.py` — DNA, capabilities, repo health |
| **ENG-0102** | Engineering Intelligence | `services/engineering.py` — cross-cutting engineering signals |
| **ENG-0103** | Security Intelligence | `scanners/` — SAST, secrets, dependency vulns |
| **ENG-0104** | Architecture Intelligence | `scanners/architecture/` — coupling, import graph |
| **ENG-0105** | Quality Intelligence | `scanners/quality/` — complexity, duplication, dead code |
| **ENG-0106** | Delivery Intelligence | `analytics/dora.py` — DORA metrics, CI telemetry proxy |
| **ENG-0107** | Business Intelligence | `business_impact.py` — business impact scoring |
| **ENG-0108** | Organization Intelligence | `organization.py` — fleet/org rollups |
| **ENG-0109** | Memory Intelligence | `fingerprint.py` — fingerprints, semantic recall hook |
| **ENG-0110** | Conversation Intelligence | `conversation.py` — multi-turn context |
| **ENG-0111** | AI Intelligence | `ai/router.py` — ModelRouter, cost governance |
| **ENG-0112** | Observability Intelligence | `platform/slo_monitor.py` — SLO/error budget |
| **ENG-0113** | Policy Intelligence | `governance/` — NL policy evaluation |

**Plus coordinator-level capabilities:**

| ENG ID | Capability | Module |
|--------|------------|--------|
| **ENG-0114** | Capability Intelligence | `capability_intelligence.py` — registry health, gap detection |
| — | Knowledge Graph Query | `knowledge_graph_query.py` |
| — | Fleet Pattern Aggregator | `fleet_pattern_aggregator.py` |

### IntelligenceBundle (what downstream layers consume)

Built by `intelligence/services/bundle.py`:

- `RepositoryIntelligence`
- `EngineeringIntelligence`
- `DeliveryIntelligence`
- `RiskIntelligence` (uses `TrendStore` time series)
- `RecommendationIntelligence`

**Data flow:** `EngineeringWorkspace` in → structured bundle out.  
**Event flow:** `IntelligenceDerived` → `FaceEventBus` → projection cache invalidation.  
**Control flow:** Only `IntelligenceCoordinator.derive()` in production (via PCC).

---

## Part 04 — Engineering Reasoning

**Coordinator:** `ReasoningCoordinator` (ENG-0201)  
**Runtime:** `ReasoningRuntime` (ENG-0213)

Reasoning turns intelligence into **decisions, predictions, scenarios, and recommendations** with governance.

| ENG ID | Engine | Module |
|--------|--------|--------|
| ENG-0202 | Strategy Registry | `strategy_registry.py` — roi_queue, comparative, scenario |
| ENG-0205 | Reasoning Graph | `reasoning_graph.py` |
| ENG-0206 | Decision Intelligence | `comparative_decision.py`, `decision_intelligence.py` |
| ENG-0207 | Prediction Engine | `prediction_engine.py` |
| ENG-0208 | Scenario Engine | `scenario_engine.py` |
| ENG-0209 | Recommendation Engine | `recommendation_engine.py` |
| ENG-0210 | Explainability | `explainability.py` — evidence traces |
| ENG-0211 | Governance | `governance.py` — **mandatory approval gate** |
| ENG-0212 | Observability | `observability.py` — trace IDs |

**Execution order inside runtime:**
1. Select strategy (`roi_queue` default for experience)
2. Build reasoning graph
3. Run decision → prediction → scenario → recommendation engines
4. Apply governance evaluation
5. Emit `ReasoningResult` with trace

**Control flow:** Fix Agent and Copilot **must** route through governance before apply.  
**Data flow:** `IntelligenceBundle` + `EngineeringWorkspace` → `ReasoningResult` (decision queue for experience).

---

## Part 05 — Engineering Experience

**Coordinator:** `ExperienceCoordinator` (ENG-0300)  
**Entry:** `compose_experience()` → `ExperienceComposeResult`

| ENG ID | Engine | Role |
|--------|--------|------|
| ENG-0301 | Context Engine | Build engineering context from workspace + intel + reasoning |
| ENG-0302 | Intent Classifier | Classify user query → widget boost |
| ENG-0303 | Experience Engine | Composition strategy selection |
| ENG-0304 | Personalization | Actor prefs, density, mode |
| ENG-0305 | Adaptive Composition | `compose_personalized()` — tier-gated adaptive vs static |
| ENG-0306 | Layout Engine | Layout zones, density, breakpoints |
| ENG-0307 | Notification Engine | Multi-channel notification hooks |
| ENG-0308 | Workspace Memory | Session continuity |
| ENG-0309 | Navigation | `build_navigation_model()` |
| ENG-0310 | Experience Search | Workspace search API |
| ENG-0311 | Experience Analytics | Gen6 analytics (feature flag) |

**Compose pipeline (control):**
```
Intent → Context → Personalization → TierFeatureGate → Adaptive/Static Composition → Layout → Result
```

**Data flow:** Reasoning decision queue enriches which widgets surface and in what order.  
**API:** `GET /v1/api/workspace/compose`, `/navigation`, `/search`.

---

## Part 06 — Presentation Platform

**Coordinator:** `PresentationCoordinator` (ENG-0400)  
**Entry:** `render_view()` → `PresentationRenderResult`

### Projection engine (ENG-0401–0404)

| ENG ID | Component | Role |
|--------|-----------|------|
| ENG-0401 | Engineering Projection | `engineering_projection.py` |
| ENG-0402 | Projection Builder | `builder.py` — **65 canonical widgets** |
| ENG-0403 | Widget Catalog | `widget_catalog.py` |
| ENG-0404 | Widget SDK | `widget_sdk.py` — custom widgets (Gen6 flag) |

### Renderers (ENG-0405–0417)

| Surface | ENG ID | Module |
|---------|--------|--------|
| Web Dashboard | ENG-0410 | `dashboard/web` |
| CLI | ENG-0411 | `cli/app.py` |
| MCP Server | ENG-0408 | `integrations/mcp_server.py` |
| IDE Integration | ENG-0409 | `integrations/ide_integration.py` |
| SARIF | ENG-0413 | `reports/sarif.py` |
| HTML/PDF | ENG-0414 | `reports/` |
| Slack/Teams | ENG-0415 | `presentation/renderers/slack_teams.py` |
| Wallboard | ENG-0416 | `presentation/renderers/wallboard.py` |
| Mobile | ENG-0417 | `presentation/renderers/mobile.py` |

**Data flow:** `ExperienceComposeResult` widget IDs + layout → `ProjectionBuilder` → `ViewDTO`.  
**Event flow:** `ProjectionBuilt` → audit; SSE pushes patches to connected clients.  
**API:** `GET /v1/api/workspace/view/{kind}` (adaptive, engineering, executive, etc.).

---

## Sprint 9 — Product Layer (non-VPAS)

**Registry:** `ProductCapabilityRegistry` in `product/registry.py`  
**Rule:** Product capabilities **consume** ENG-* services; they do **not** register as platform capabilities.

| ID | Product | Package | Consumes (key ENG) |
|----|---------|---------|-------------------|
| PC-01 | Engineering Identity | `product/identity/` | ENG-0004, 0101, 0109, 0209, 0304 |
| PC-02 | Engineering Voice | `product/voice/` | ENG-0107, 0110, 0111, 0206, 0210, 0406, 0414 |
| PC-03 | AI Fix Agent | `product/fix_agent/` | ENG-0206, 0211, 0705, 0712 |
| PC-04 | Engineering Copilot | `product/copilot/` | ENG-0100, 0201, 0210, 0408 |
| PC-05 | Enterprise Features | `product/enterprise/` | ENG-0700, 0800, 0808, 0812 |
| **DDE** | Developer Delight Engine | `product/delight/` | ENG-0210, 0211, 0304, 0805 |

All product features are **feature-flag gated** (`product.identity`, `product.delight`, etc.).

---

## DDE — Developer Delight Engine (humor + narrative)

**Entry:** `DelightRuntime.generate(kind, workspace, policy)`  
**Flag:** `product.delight`

### Delight engines (humor generation)

| Kind | Engine method | Tone | Target (§68) |
|------|---------------|------|--------------|
| `roast` | `DelightEngines.roast()` | playful | **Repository habits only** — never individuals |
| `compliment` | `.compliment()` | playful | Evidence-based credit |
| `wrapped` | `.wrapped()` | educational | Year-in-review style |
| `celebrate` | `.celebrate()` | playful | Progress celebration |

### Guardrail pipeline (§67) — nothing bypasses this

Every delight/voice output passes **seven stages** in `product/delight/guardrails.py`:

```
Engineering Evidence → Confidence → Policy → Privacy → Audience → Tone → Safety → Output
```

Only after `GuardrailPipeline.validate()` **PASS** does `LLMFormatter` (§69) format the narrative.  
Enterprise policy (`DelightPolicy`) can disable humor, roast, or specific experience kinds (§72).

**Control flow:** DDE → PCC (workspace) → Guardrails → Engines → Formatter.  
**Data flow:** Facts from `EngineeringWorkspace.repository_summary` (grade, score, findings).  
**Safety:** Payload `target: repository` always — individuals are forbidden targets.

---

## Part 07 — Engineering Operating System

**Coordinator:** `EngineeringOSCoordinator` (ENG-0700)

### Command Bus (ENG-0712) — typed commands

| Command | Delegates to |
|---------|--------------|
| `scan.run` | ScanManager → Pipeline |
| `workspace.build` | WorkspaceService |
| `fleet.scan` | Fleet scheduler |
| `agent.propose` | AgentRuntime (flag + governance) |
| `capability.invoke` | CapabilityRuntime |

### Key OS runtimes

| ENG ID | Runtime | Role |
|--------|---------|------|
| ENG-0710 | CapabilityRuntime | Invoke any ENG-* via registry |
| ENG-0714 | FeatureFlagsRuntime | Gates Gen6/7/8 + OS commands |
| ENG-0705 | AgentRuntime | Autonomous agent proposals |
| ENG-0704 | Job Engine | `app/job_orchestrator.py` |
| ENG-0713 | OSEventRouter | Unified event dispatch |
| ENG-0717 | Cluster Runtime | Gen6 scale-out (flag) |
| ENG-0719 | Operations Manager | SLO health, incident hooks |

**Control flow:** `PCC.operate(command)` → `OSC.dispatch()` → `CommandBus` → executor.  
**Event flow:** Every dispatch → audit JSONL; job outcomes → `OutcomeEventBus`.

---

## Part 08 — Enterprise Platform

**Coordinator:** `EnterpriseCoordinator` (ENG-0800)

| ENG ID | Capability | Module |
|--------|------------|--------|
| ENG-0801 | Organization | `enterprise/organization.py` |
| ENG-0802 | Multi-Tenancy | `store/tenant_router.py` |
| ENG-0803 | Identity | `trust/identity.py` |
| ENG-0804 | RBAC | `trust/scopes.py` |
| ENG-0805 | Enterprise Policy | `governance/` |
| ENG-0806 | Compliance | `compliance/` |
| ENG-0807 | Audit Platform | `trust/audit.py` |
| ENG-0808 | Licensing | `enterprise/licensing.py` — **tier entitlement** |
| ENG-0809 | Capability Packs | `enterprise/capability_packs.py` (Gen6) |
| ENG-0810 | Plugin Marketplace | `ecosystem/marketplace_service.py` |
| ENG-0811 | Fleet Management | `fleet/` |
| ENG-0812 | Portfolio | `enterprise/portfolio.py` |
| ENG-0813 | Enterprise Analytics | `enterprise/analytics.py` (Gen6) |
| ENG-0814 | Data Residency | `store/residency.py` |
| ENG-0815 | Enterprise Admin | `enterprise/admin.py` |

**Control flow:** Every enterprise op checks `check_license()` first. License gates OS `CapabilityRuntime` for entitled ENG IDs.  
**API:** `/v1/api/enterprise/license`, `/portfolio/{org_id}`, `/operations`.

---

## Event Spine — how events move

Three buses — **never merged** (`EVENT_SPINE_SPECIFICATION.md`):

| Bus | Events | Consumers |
|-----|--------|-----------|
| **FaceEventBus** | ScanCompleted, SnapshotPersisted, IntelligenceDerived, ProjectionBuilt, ReportExported | ReadModelCache invalidation, audit |
| **ScanSSE** | Scan stage progress, workspace patch stream | CLI watch, dashboard live updates |
| **OutcomeEventBus** | Job/fleet/billing outcomes | Fleet materializer, analytics |

**Routing:** Producers → `OSEventRouter` (ENG-0713) → `EventSpineRouter` (ENG-0006) → correct bus.

**Why events exist:** To **invalidate stale projections** and **stream progress** — not to replace the deterministic rebuild path from snapshot.

---

## End-to-end walkthrough (one user journey)

### Journey A — Developer opens adaptive dashboard

1. **CONTROL:** Browser → `GET /v1/api/workspace/view/adaptive` → `PCC.present()`
2. **CONTROL:** PCC → `build_workspace()` → `derive_intelligence()` → `reason()` → `compose_experience()` → `render_view()`
3. **DATA:** Snapshot → Workspace → Bundle → ReasoningResult → ExperienceResult → ViewDTO
4. **EVENT:** Each persist/derive/build publishes face events; SSE may stream patches
5. **DATA:** ViewDTO returned to Next.js shell → 65 widgets rendered

### Journey B — Developer requests a roast (DDE)

1. **CONTROL:** `POST /v1/api/product/delight/roast` → `DelightRuntime`
2. **DATA:** Workspace facts extracted (grade, score, findings)
3. **CONTROL:** `GuardrailPipeline` validates evidence + policy + safety
4. **DATA:** `LLMFormatter` produces narrative with citations
5. **EVENT:** Audit if enterprise policy requires logging

### Journey C — CI scan on pull request

1. **CONTROL:** GitHub → `review-pr` → `operate("scan.run")` or direct pipeline
2. **DATA:** 6 stages → ScanResult → SnapshotStore
3. **EVENT:** ScanCompleted + SSE progress
4. **CONTROL:** Gate may call reasoning for top criticals
5. **DATA:** Pass/block decision to developer

---

## Diagram files (v2)

| File | Content |
|------|---------|
| `full_stack_architectural_workflow.mmd` | v9 high-level overview |
| `full_stack_architectural_workflow_v2.mmd` | **v2 low-level E2E** (this guide's primary diagram) |
| `v2_e2e_sequence.mmd` | Numbered sequence: scan → view → delight → copilot → fix |
| `v2_product_dde_flow.mmd` | DDE guardrails + delight engines detail |
| `data_pipeline_flow.mmd` | Data-only pipeline |
| `event_spine_flow.mmd` | Event-only topology |
| `full_stack_architectural_workflow.html` | Interactive tabbed viewer |

Open `full_stack_architectural_workflow.html` in a browser — select **v2 Low-Level E2E** tab after regenerating the viewer.

---

## What Sprint 11 will harden (context)

The architecture in these diagrams is **correct and live**. Sprint 11 promotes `partial` → `implemented` depth (pgvector memory, full PDF, licensing runtime ENG-0709, upgrade manager ENG-0721, catalog sync) without changing this structure.

---

*VPAS defines architecture. The repository implements it. These diagrams reflect the repository as of Gen8 sign-off.*
