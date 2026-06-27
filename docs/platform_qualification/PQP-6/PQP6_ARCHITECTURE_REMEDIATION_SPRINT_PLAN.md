# PQP-6 Architecture Remediation Sprint Plan

**Status:** Planning document — consolidates both architecture reviews (2026-06-27)  
**Source reviews:**
- Review A — Principal Platform Architect audit (score **84/100**, CONDITIONAL APPROVE)
- Review B — Platform Qualification architecture audit (score **86/100**, Approve for PQP / hold Phase 6)

**Companion plan:** [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md) — code-level fixes; this plan covers **ADRs, contracts, facades, and boundary hardening**.

**Goal:** Close **100%** of architecture findings; pass **all 7 Phase 6 architecture gates** before Phase 6 feature implementation.

**Duration:** 12 two-week sprints (24 weeks)  
**Team assumption:** 1 architect + 2–3 engineers (architecture sprints are ADR-heavy; implementation executes in parallel per cross-links)

**Process gate (every sprint):**
1. ADR/RFC merged before code that depends on it  
2. Reject-first architecture re-audit of sprint scope  
3. No Gen1–Gen3 internal changes except Architect-approved doc/API boundary work  
4. `make check` green after any code delivered  
5. Sprint sign-off when all mapped finding IDs → ✅ Done

---

## Review comparison summary

| Dimension | Review A (84) | Review B (86) | Agreement |
|---|---:|---:|---|
| Verdict | CONDITIONAL APPROVE | Approve PQP; hold Phase 6 | **Same posture** |
| 5-year evolution | Yes, with 3 RC1 gates | Yes, with 7 architecture gates | **Same** |
| Strongest strength | Frozen gens + store + orchestrator design | Same + trust metadata + workspace aggregate | **Identical** |
| #1 risk | Orchestrator bypass | Surfaces trigger execution independently | **Same finding** |
| #2 risk | No job seam | Sync scan/workspace under Phase 6 load | **Same** |
| #3 risk | Capability taxonomy | Capability terminology inconsistent | **Same** |
| Unique depth | Gen4→Gen1 integration leak, trust gateway ADR, import-linter | Gen3 outcome bus, dashboard/MCP facade, registry governance, 12 missing abstractions, coupling table | **Complementary** |

**Who did better:**
- **Review B** — richer Phase 5/6 gate framework, Gen3/Gen4/Gen5 depth, coupling assessment, missing-abstractions inventory, enterprise conclusion.
- **Review A** — sharper on Gen4 integration boundary violation, trust enforcement ADR, import mechanics, dual publish architecture.

**Neither review contradicts the other.** Review B is more exhaustive on platform evolution; Review A is sharper on specific boundary leaks. Use both.

---

## Finding inventory — complete traceability

Nothing omitted from either review.

| ID | Source | Class | Finding | Sprint | Impl cross-ref |
|---:|---|---|---|---:|---|
| AR-RC1-1 | Both | RC1 | Surfaces bypass orchestrator via `create_workspace()` / `from_pipeline()` | AS1 | IR-E2 S2 |
| AR-RC1-2 | Both | RC1 | No first-class job orchestration seam for Phase 6 | AS2 | — |
| AR-RC1-3 | Both | RC1 | Capability taxonomy conflict (Gen4 vs inventory vs Phase 6 IDs) | AS3 | — |
| AR-V1-1 | Both | V1 | `policy/` vs `governance/` dual control plane | AS4 | IR-E8 S7 |
| AR-V1-2 | Both | V1 | Product surfaces in-process, no service contracts | AS5 | — |
| AR-V1-3 | Both | V1 | `EngineeringWorkspace` god-aggregate risk | AS6 | — |
| AR-V1-4 | Both | V1 | Runtime bridge adapter-shaped, no `RuntimeContext` domain | AS7 | IR-E7 S6 |
| AR-V1-5 | Both | V1 | Store backend-strong, query/index-weak | AS8 | — |
| AR-V1-6 | B | V1 | Platform status docs contradict (lifecycle governance) | AS0 | — |
| AR-V1-7 | A | V1 | Gen4 integrations reach into Gen1 directly (composition leak) | AS10 | IR-E2 S2 |
| AR-V1-8 | A | V1 | Trust/RBAC no architectural enforcement point for Org+ surfaces | AS10 | IR-E4 S3 |
| AR-V1-9 | A | V1 | Platform Core import boundaries conceptual only | AS11 | IR-E8 S7 |
| AR-V1.1-1 | A | V1.1 | Gen1 public API exposes reserved `NotImplementedError` methods | AS11 | IR-E10 S9 |
| AR-V1.1-2 | A | V1.1 | Gen5 scaffolds (`saas/`, `autonomous/`) without generational ADR | AS11 | IR-E10 S9 |
| AR-V1.1-3 | A | V1.1 | Dual publish architecture undocumented (workflow vs copilot) | AS10 | IR-E6 S5 |
| AR-V1.1-4 | B | V1.1 | Gen3 outcome ingestion opportunistic (bridges only, no contract) | AS9 | — |
| AR-V1.1-5 | B | V1.1 | Gen4 marketplace contracts premature as platform API | AS11 | — |
| AR-V1.1-6 | B | V1.1 | Dashboard `server.py` is platform API gateway (facade coupling) | AS10 | — |
| AR-V1.1-7 | B | V1.1 | MCP server centralizes unrelated tool routes | AS10 | IR-E9 S8 |
| AR-V1.1-8 | B | V1.1 | `devtools/` overlaps Gen4 explain/impact semantics | AS10 | IR-E5 S4 |
| AR-V1.1-9 | B | V1.1 | `analytics/dora` reads store not Gen3 (proxy semantics) | AS9 | IR-E5 S4 |
| AR-V1.1-10 | B | V1.1 | Registry proliferation without central governance | AS11 | — |
| AR-V1.1-11 | A | V1.1 | Copilot 91-file surface needs stability tier marking | AS11 | — |
| AR-G1-1 | B | V1.1 | Gen1 downstream modules reinterpret raw scan shapes | AS6 | — |
| AR-G2-1 | B | V1.1 | Gen2 fleet file-registry; needs durable org registry contract | AS8 | — |
| AR-G4-1 | B | V1.1 | Gen4 multi-agent planning must not reuse planner without new gate | AS11 | — |
| AR-G5-1 | B | V1.1 | `autonomous/engine.py` must be quarantined until Phase 6 qual | AS11 | — |
| AR-PI-1 | B | V1.1 | Outcomes/adapters not unified event bus | AS9 | — |
| AR-L-1 | A | Low | `DeploymentProfile` ignored when surfaces call `create_workspace()` | AS1 | IR-E2 S2 |
| AR-L-2 | A | Low | Search reads workspace not store index (Phase 6 scale risk) | AS8 | — |
| AR-L-3 | A | Low | Monorepo wheel bundles CLI + dashboard (no deployable cells) | AS12 | IR-E11 S10 |
| AR-L-4 | A | Low | MCP in `integrations/` vs `api/` ownership ambiguity | AS10 | — |
| AR-L-5 | B | Low | Dashboard should consume platform services, not be the boundary | AS10 | — |
| AR-MA-1 | B | Meta | 12 missing abstractions (see AS2–AS11 deliverables) | AS2–AS11 | — |
| AR-P6-G1 | B | Gate | Execution/job orchestration gate | AS2 | — |
| AR-P6-G2 | B | Gate | Capability taxonomy gate | AS3 | — |
| AR-P6-G3 | B | Gate | Service boundary gate | AS5 | — |
| AR-P6-G4 | B | Gate | Store scale/index gate | AS8 | — |
| AR-P6-G5 | B | Gate | Marketplace trust gate | AS11 | — |
| AR-P6-G6 | B | Gate | Runtime context gate | AS7 | — |
| AR-P6-G7 | B | Gate | Status governance gate | AS0 | — |

**Totals:** 40 tracked items — 0 pre-fixed; 7 Phase 6 gates; 12 missing abstractions delivered across sprints.

---

## Epic map

| Epic ID | Name | Closes | Sprints |
|---|---|---|---:|
| **AR-E0** | Status governance & architecture baseline | AR-V1-6, AR-P6-G7 | AS0 |
| **AR-E1** | Execution authority & preview path | AR-RC1-1, AR-L-1 | AS1 |
| **AR-E2** | Job orchestration contracts (ADR-007) | AR-RC1-2, AR-MA-1 (partial), AR-P6-G1 | AS2 |
| **AR-E3** | Capability taxonomy RFC | AR-RC1-3, AR-P6-G2 | AS3 |
| **AR-E4** | Governance domain consolidation | AR-V1-1 | AS4 |
| **AR-E5** | Product service boundary layer | AR-V1-2, AR-P6-G3 | AS5 |
| **AR-E6** | Workspace subdocument versioning | AR-V1-3, AR-G1-1 | AS6 |
| **AR-E7** | Runtime context domain model | AR-V1-4, AR-P6-G6 | AS7 |
| **AR-E8** | Store query & index contracts | AR-V1-5, AR-G2-1, AR-L-2, AR-P6-G4 | AS8 |
| **AR-E9** | Outcome & learning ingestion architecture | AR-V1.1-4, AR-V1.1-9, AR-PI-1 | AS9 |
| **AR-E10** | Surface modularization & trust gateway | AR-V1-7/8, AR-V1.1-6/7/8, AR-L-4/5 | AS10 |
| **AR-E11** | Gen5 quarantine, registry & API governance | AR-V1-9, AR-V1.1-1/2/5/10/11, AR-G4-1, AR-G5-1, AR-P6-G5 | AS11 |
| **AR-E12** | Phase 6 architecture sign-off | All gates, AR-L-3 | AS12 |

---

## Dependency graph

```mermaid
flowchart TB
    AS0[AS0 Status governance]
    AS1[AS1 Execution authority]
    AS2[AS2 Job contracts]
    AS3[AS3 Capability taxonomy]
    AS4[AS4 Governance domain]
    AS5[AS5 Service boundaries]
    AS6[AS6 Workspace subdocs]
    AS7[AS7 Runtime context]
    AS8[AS8 Store indexes]
    AS9[AS9 Outcome bus]
    AS10[AS10 Surface modularization]
    AS11[AS11 Gen5 registry governance]
    AS12[AS12 Phase 6 sign-off]

    AS0 --> AS1
    AS0 --> AS3
    AS1 --> AS5
    AS1 --> AS6
    AS2 --> AS5
    AS2 --> AS8
    AS3 --> AS11
    AS4 --> AS5
    AS5 --> AS10
    AS6 --> AS10
    AS7 --> AS9
    AS8 --> AS12
    AS9 --> AS12
    AS10 --> AS12
    AS11 --> AS12
```

**Parallel with implementation plan:** Run AS0–AS1 alongside IR S0–S1; AS1 code delivery = IR-E2 S2; AS10 trust = IR-E4 S3.

---

## Sprint AS0 (Weeks 1–2) — Status governance gate

**Epic:** AR-E0 | **Gate:** AR-P6-G7

| Task | Deliverable | Finding IDs |
|---|---|---|
| Reconcile `PLATFORM_STATUS.md`, `BUILD_STATUS_GAP_MATRIX.md`, Phase 5 wave metadata | Single `PLATFORM_LIFECYCLE_TABLE.md` (authoritative) | AR-V1-6 |
| Mark Phase 5 frozen v1.0.0, Wave D complete, integration RC status | Lifecycle table rows with date + evidence link | AR-V1-6 |
| Add PQP rule: qualification blocked if lifecycle docs disagree | `PQP_STATUS.md` gate checklist | AR-V1-6 |
| Architecture baseline snapshot (import graph, surface call graph) | `docs/platform_qualification/PQP-6/remediation/ARCH_BASELINE.md` | — |

**Exit criteria:**
- [ ] One lifecycle table; no contradictory “Wave B complete” vs “frozen”
- [ ] AR-V1-6, AR-P6-G7 → ✅ Done

---

## Sprint AS1 (Weeks 3–4) — Execution authority gate

**Epic:** AR-E1 | **ADR:** ADR-008 Execution Authority

| Task | Deliverable | Finding IDs |
|---|---|---|
| Write ADR-008: production surfaces MUST use orchestrator or `IntelligenceExecutionService` | `docs/adr/ADR-008-execution-authority.md` | AR-RC1-1 |
| Define `IntelligenceExecutionService` protocol + local impl wrapping orchestrator | `src/venruk/app/execution_service.py` (new) | AR-RC1-1 |
| Mark `WorkspaceBuilder.from_pipeline()` `@preview_only` in docstring + architecture doc | `workspace/builder.py`, ADR-008 | AR-RC1-1 |
| Route `create_workspace()` through execution service (default) | `workspace/api.py` | AR-RC1-1, AR-L-1 |
| Migrate dashboard, MCP, search, devtools, GitHub App, runtime bridge to service | all `create_workspace()` call sites | AR-RC1-1 |
| Profile-aware: service respects `DeploymentProfile` for Gen2/Gen3 steps | `execution_service.py` | AR-L-1 |

**Cross-ref:** Full code migration = [IR-E2 S2](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s2-weeks-5-6--orchestrator-as-single-composition-hub)

**Exit criteria:**
- [ ] ADR-008 accepted
- [ ] Architecture call graph: zero production `from_pipeline()` without preview flag
- [ ] AR-RC1-1, AR-L-1 → ✅ Done

---

## Sprint AS2 (Weeks 5–6) — Job orchestration contracts

**Epic:** AR-E2 | **Gate:** AR-P6-G1 | **ADR:** ADR-007 Job Orchestration

| Task | Deliverable | Finding IDs |
|---|---|---|
| Define contracts (no distributed impl yet): `IntelligenceJob`, `JobStep`, `JobLease`, `JobResult`, `JobEvent`, `TenantExecutionContext` | `src/venruk/platform/job_contracts.py` or `docs/architecture/contracts/` | AR-RC1-2, AR-MA-1 |
| Write ADR-007: orchestrator = local executor; job facade = Phase 6 scale layer | `docs/adr/ADR-007-job-orchestration.md` | AR-RC1-2 |
| Map orchestrator steps → `JobStep` enum (scan, context, gen1, gen2, gen3, specialist, gov, review) | ADR appendix | AR-RC1-2 |
| Stub `JobOrchestrator` interface + `LocalJobOrchestrator` delegating to orchestrator | `src/venruk/app/job_orchestrator.py` (new, stub) | AR-RC1-2 |
| Document foreground (CLI) vs background (SaaS worker) execution modes | ADR-007 | AR-RC1-2 |

**Do NOT:** Implement Redis/SQS/worker fleet in this sprint — contracts only.

**Exit criteria:**
- [ ] ADR-007 merged; contracts importable without circular deps
- [ ] AR-RC1-2, AR-P6-G1, AR-MA-1 (job types) → ✅ Done

---

## Sprint AS3 (Weeks 7–8) — Capability taxonomy gate

**Epic:** AR-E3 | **Gate:** AR-P6-G2

| Task | Deliverable | Finding IDs |
|---|---|---|
| Write Capability Taxonomy RFC | `docs/architecture/CAPABILITY_TAXONOMY_RFC.md` | AR-RC1-3 |
| Define namespaces: `copilot_capability_key`, `capability_inventory_name`, `platform_capability_id`, `capability_pack_id` | RFC §3 | AR-RC1-3 |
| Add aliasing table: Gen4 keys → inventory names (no renames) | RFC appendix | AR-RC1-3 |
| Add validation helper: `resolve_capability_alias(name) -> typed enum` | `platform/capability_taxonomy.py` (new) | AR-RC1-3 |
| Update `capability_inventory.py` docstring to reference RFC | `platform/capability_inventory.py` | AR-RC1-3 |

**Exit criteria:**
- [ ] RFC approved by Architect
- [ ] No new public capability ID introduced without RFC namespace
- [ ] AR-RC1-3, AR-P6-G2 → ✅ Done

---

## Sprint AS4 (Weeks 9–10) — Governance domain consolidation

**Epic:** AR-E4

| Task | Deliverable | Finding IDs |
|---|---|---|
| Write ADR: `governance/` = canonical policy domain | `docs/adr/ADR-009-governance-domain.md` | AR-V1-1 |
| Move `PolicyEngine` behind `governance.adapters.ci` shim | `governance/adapters/ci.py` (new), deprecate direct `policy/` imports | AR-V1-1 |
| Update API, MCP, CLI to import from adapter | `api/server.py`, `mcp_server.py`, `cli/commands/ci.py` | AR-V1-1 |
| Document: license policy = `sbom/` + governance; CI gate = adapter | ADR-009 | AR-V1-1 |

**Cross-ref:** Code move = [IR-E8 S7](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s7-weeks-15-16--package-hygiene--import-boundaries)

**Exit criteria:**
- [ ] ADR-009 merged; `policy/engine.py` deprecated with re-export shim
- [ ] AR-V1-1 → ✅ Done

---

## Sprint AS5 (Weeks 11–12) — Service boundary gate

**Epic:** AR-E5 | **Gate:** AR-P6-G3

| Task | Deliverable | Finding IDs |
|---|---|---|
| Define service protocols in `src/venruk/services/` | New package | AR-V1-2 |
| `WorkspaceService` — get/create workspace via execution service | `services/workspace_service.py` | AR-V1-2 |
| `ReviewService` — access canonical Review + publish registry | `services/review_service.py` | AR-V1-2 |
| `RuntimeCorrelationService` — wrap runtime bridge | `services/runtime_service.py` | AR-V1-2 |
| `DevToolsService` — explain/impact/reachability | `services/devtools_service.py` | AR-V1-2 |
| `CapabilityInventoryService` — read-only inventory | `services/capability_service.py` | AR-V1-2 |
| Local implementations compose existing modules; no frozen gen changes | `services/local/` | AR-V1-2 |
| Architecture doc: surfaces depend on services, not builders | `docs/architecture/03-integration/SERVICE_BOUNDARY.md` | AR-V1-2 |

**Exit criteria:**
- [ ] Dashboard, MCP, REST import from `services/` not `workspace.api` directly (AS10 completes routing)
- [ ] SERVICE_BOUNDARY.md reviewed
- [ ] AR-V1-2, AR-P6-G3 → ✅ Done

---

## Sprint AS6 (Weeks 13–14) — Workspace subdocument versioning

**Epic:** AR-E6

| Task | Deliverable | Finding IDs |
|---|---|---|
| Design subdocument schema: `review.v1`, `runtime.v1`, `dashboard.v1`, `ide.v1`, `fleet.v1`, `capabilities.v1` | `docs/architecture/contracts/workspace_subdocuments.md` | AR-V1-3 |
| Refactor `EngineeringWorkspace` to compose typed sub-payloads (backward-compatible `to_dict()`) | `workspace/models.py` | AR-V1-3 |
| Migrate builder to populate subdocuments | `workspace/builder.py` | AR-V1-3 |
| Document: downstream must not reinterpret raw scan fields; use Gen1 APIs | `GEN1_3_WIRING_GUIDE.md` addendum | AR-G1-1 |
| Version bump `WORKSPACE_API_VERSION` with migration note | `workspace/models.py` | AR-V1-3 |

**Exit criteria:**
- [ ] Existing workspace tests pass (compat layer)
- [ ] Subdocument types documented
- [ ] AR-V1-3, AR-G1-1 → ✅ Done

---

## Sprint AS7 (Weeks 15–16) — Runtime context gate

**Epic:** AR-E7 | **Gate:** AR-P6-G6

| Task | Deliverable | Finding IDs |
|---|---|---|
| Define domain models: `RuntimeContext`, `DeploymentContext`, `ServiceIdentity`, `EnvironmentScope`, `RuntimeSignal`, `RuntimeCorrelationEvidence` | `src/venruk/integrations/runtime/models.py` (extend) | AR-V1-4, AR-MA-1 |
| Refactor Datadog/Sentry/K8s hooks to emit `RuntimeSignal` not raw dicts | `integrations/runtime/*.py` | AR-V1-4 |
| `RuntimeCorrelator` consumes `RuntimeContext` + workspace subdoc `runtime.v1` | `integrations/runtime/correlator.py` | AR-V1-4 |
| Architecture doc: provider-neutral runtime layer | `docs/architecture/03-integration/RUNTIME_CONTEXT.md` | AR-V1-4 |

**Cross-ref:** K8s needle extraction = [IR-E7 S6](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s6-weeks-13-14--runtime-bridge-performance--k8s-correlation)

**Exit criteria:**
- [ ] No new runtime provider adds ad hoc dict schema without `RuntimeSignal`
- [ ] AR-V1-4, AR-P6-G6, AR-MA-1 (runtime types) → ✅ Done

---

## Sprint AS8 (Weeks 17–18) — Store scale & index gate

**Epic:** AR-E8 | **Gate:** AR-P6-G4

| Task | Deliverable | Finding IDs |
|---|---|---|
| Define ABCs: `FindingIndex`, `ScanSnapshotIndex`, `DeploymentIndex`, `WorkspaceIndex`, `TenantStoreRouter` | `src/venruk/store/indexes.py` (new) | AR-V1-5, AR-MA-1 |
| Filesystem impl: lightweight indexes over existing manifests (no sharding yet) | `store/_filesystem_indexes.py` | AR-V1-5 |
| Postgres stub interfaces for Phase 6 | `store/_postgres_indexes.py` (stub) | AR-V1-5 |
| Define `OrganizationRegistry` contract for Gen2 durable fleet | `fabric/registry_contract.py` or doc | AR-G2-1 |
| Search service reads `FindingIndex` not full workspace rebuild | `search/api.py` (future path documented) | AR-L-2 |
| ADR-010 Store Index Architecture | `docs/adr/ADR-010-store-indexes.md` | AR-V1-5 |

**Exit criteria:**
- [ ] Public index ABCs importable; one integration test per index type
- [ ] AR-V1-5, AR-G2-1, AR-L-2, AR-P6-G4, AR-MA-1 (index types) → ✅ Done

---

## Sprint AS9 (Weeks 19–20) — Outcome & learning ingestion architecture

**Epic:** AR-E9

| Task | Deliverable | Finding IDs |
|---|---|---|
| Define `OutcomeEvent` contract + `LearningIngestionService` public API | `learning/ingestion.py` (facade) or `platform/outcome_contracts.py` | AR-V1.1-4, AR-PI-1, AR-MA-1 |
| Unify specialists/governance/copilot bridges to single ingestion path | `specialists/bridge.py`, `governance/bridge.py` | AR-V1.1-4 |
| Sketch event bus interface (in-process pub/sub for Phase 5; queue adapter Phase 6) | `platform/event_bus.py` (new) | AR-PI-1 |
| DORA architecture: proxy export schema `dora.proxy.v1`; canonical analytics via Gen3 later | `analytics/dora.py` doc + schema | AR-V1.1-9 |
| ADR-011 Outcome Ingestion | `docs/adr/ADR-011-outcome-ingestion.md` | AR-PI-1 |

**Cross-ref:** DORA code fixes = [IR-E5 S4](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s4-weeks-9-10--wave-d-correctness-devtools-dora-http-client)

**Exit criteria:**
- [ ] All outcome recording paths documented in ADR-011
- [ ] AR-V1.1-4, AR-V1.1-9, AR-PI-1 → ✅ Done

---

## Sprint AS10 (Weeks 21–22) — Surface modularization & trust gateway

**Epic:** AR-E10

| Task | Deliverable | Finding IDs |
|---|---|---|
| Split dashboard into route modules delegating to services | `dashboard/routes/` (new) | AR-V1.1-6, AR-L-5 |
| Split MCP into domain tool modules (`mcp/tools/workspace.py`, etc.) | `integrations/mcp/` package | AR-V1.1-7, AR-L-4 |
| ADR-012 Trust Gateway: Org+ surfaces require `IdentityContext` | `docs/adr/ADR-012-trust-gateway.md` | AR-V1-8 |
| Gen4 integrations consume `PlatformResult` from execution service only | `copilot/integrations/*.py` | AR-V1-7 |
| `DevToolsService` facade; document overlap with Gen4 long-term | `services/devtools_service.py` | AR-V1.1-8 |
| Publish architecture doc (workflow vs copilot paths) | `docs/architecture/03-integration/phase5/PUBLISH_ARCHITECTURE.md` | AR-V1.1-3 |

**Cross-ref:** RBAC wiring = [IR-E4 S3](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s3-weeks-7-8--dashboard-hardening); copilot adapter = IR-E2 S2

**Exit criteria:**
- [ ] `dashboard/server.py` ≤ 200 lines (router composition only)
- [ ] ADR-012 merged
- [ ] AR-V1-7, AR-V1-8, AR-V1.1-3/6/7/8, AR-L-4/5 → ✅ Done

---

## Sprint AS11 (Weeks 23–24) — Gen5 quarantine, registry & API governance

**Epic:** AR-E11 | **Gate:** AR-P6-G5 (partial)

| Task | Deliverable | Finding IDs |
|---|---|---|
| ADR-006 Gen5 Boundary: autonomous/SaaS experimental until Phase 6 qual | `docs/adr/ADR-006-gen5-boundary.md` | AR-V1.1-2, AR-G5-1 |
| Mark `autonomous/`, `saas/` with `__experimental__ = True` | package `__init__.py` | AR-G5-1 |
| Mark `copilot/marketplace/`, `ecosystem/marketplace.py` as internal/preparatory | docstrings + ADR | AR-V1.1-5, AR-P6-G5 |
| Registry Governance RFC: central catalog of all registries + ownership | `docs/architecture/REGISTRY_GOVERNANCE_RFC.md` | AR-V1.1-10 |
| Gen1 query API: split public vs `_reserved` in docs; optional `@deprecated` on reserved | Architect-approved doc only | AR-V1.1-1 |
| Copilot stability tiers: `stable` / `internal` / `experimental` on registries | `copilot/capabilities/registry.py` doc | AR-V1.1-11 |
| ADR gate: multi-agent planning cannot reuse CopilotPlanner without ADR-013 | `docs/adr/ADR-013-multi-agent-gate.md` | AR-G4-1 |
| import-linter layer contracts | `pyproject.toml`, `.importlinter` | AR-V1-9 |

**Cross-ref:** import-linter CI = [IR-E8 S7](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md#sprint-s7-weeks-15-16--package-hygiene--import-boundaries)

**Exit criteria:**
- [ ] ADR-006, Registry RFC, ADR-013 merged
- [ ] import-linter green
- [ ] AR-V1-9, AR-V1.1-1/2/5/10/11, AR-G4-1, AR-G5-1, AR-P6-G5 → ✅ Done

---

## Sprint AS12 (Weeks 25–26) — Phase 6 architecture sign-off

**Epic:** AR-E12

| Task | Deliverable | Finding IDs |
|---|---|---|
| Verify all 7 Phase 6 architecture gates | `PQP6_ARCHITECTURE_GATES_REPORT.md` | AR-P6-G1…G7 |
| Deployable cell architecture note (CLI vs dashboard vs worker) | `docs/architecture/DEPLOYABLE_CELLS.md` | AR-L-3 |
| Re-run PQP-6 architecture category (manual or `run_pqp6.py`) | PQP-6 results v4 | — |
| Merge architecture + implementation completion reports | `PQP6_REMEDIATION_MASTER_REPORT.md` | — |
| Architect sign-off: Phase 6 implementation may begin | `PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md` | — |

**Target scores after remediation:**
- Architecture dimension: **≥ 92/100**
- All 40 finding IDs → ✅ Done
- Phase 6 gates: **7/7 PASS**

**Exit criteria:**
- [ ] Phase 6 architecture clearance issued
- [ ] AR-L-3 documented; deployable cells roadmap accepted
- [ ] Full traceability matrix 100% complete

---

## Sprint summary

| Sprint | Weeks | Focus | Findings | Phase 6 gate |
|---|---:|---|---:|---|
| AS0 | 1–2 | Status governance | 2 | G7 |
| AS1 | 3–4 | Execution authority | 2 | — |
| AS2 | 5–6 | Job contracts | 2 | G1 |
| AS3 | 7–8 | Capability taxonomy | 1 | G2 |
| AS4 | 9–10 | Governance domain | 1 | — |
| AS5 | 11–12 | Service boundaries | 1 | G3 |
| AS6 | 13–14 | Workspace subdocs | 2 | — |
| AS7 | 15–16 | Runtime context | 2 | G6 |
| AS8 | 17–18 | Store indexes | 4 | G4 |
| AS9 | 19–20 | Outcome ingestion | 3 | — |
| AS10 | 21–22 | Surface modularization | 7 | — |
| AS11 | 23–24 | Gen5 & registry gov | 8 | G5 |
| AS12 | 25–26 | Sign-off | 2 | All |

---

## Master plan coordination

Architecture and implementation plans run **in parallel** with explicit sync points:

| Week | Architecture | Implementation |
|---:|---|---|
| 1–2 | AS0 lifecycle docs | IR S0 verify fixes |
| 3–4 | AS1 ADR-008 + execution service | IR S1 CI + S2 orchestrator (same PR acceptable) |
| 5–6 | AS2 job contracts (ADR only) | IR S2 continues |
| 7–8 | AS3 capability RFC | IR S3 dashboard |
| 9–10 | AS4 governance ADR | IR S4 Wave D bugs |
| 11–12 | AS5 service layer | IR S5 publish |
| 13–14 | AS6 workspace subdocs | IR S6 runtime perf |
| 15–16 | AS7 runtime context | IR S7 package hygiene |
| 17–18 | AS8 store indexes | IR S8 IDE/MCP |
| 19–20 | AS9 outcome bus | IR S9 tests |
| 21–22 | AS10 surface split | IR S10 packaging |
| 23–26 | AS11–AS12 gates + sign-off | IR S10 sign-off + PQP re-run |

**Rule:** No Phase 6 scale **features** until AS12 clearance. Phase 5 remediation (IR plan) may complete earlier.

---

## Non-breaking rules (architecture-specific)

1. **ADR before refactor** — no service layer migration without ADR-008/ADR service boundary doc  
2. **Contracts before distributed impl** — job indexes, event bus = interfaces first  
3. **Additive workspace migration** — subdocuments via compat shim on `to_dict()`  
4. **No Gen1–3 logic changes** — architecture sprint may add facades, not engine edits  
5. **Alias, don't rename** — capability taxonomy uses aliasing per RFC  
6. **Preview path explicit** — `from_pipeline()` never silent in production  

---

## Final sign-off checklist

- [ ] All 40 architecture finding IDs ✅ Done
- [ ] 7/7 Phase 6 architecture gates PASS
- [ ] ADRs 006–013 + Capability RFC + Registry RFC merged
- [ ] `IntelligenceExecutionService` is sole production execution authority
- [ ] Job contracts defined (ADR-007)
- [ ] Service layer exists; dashboard/MCP consume services
- [ ] Workspace subdocuments versioned
- [ ] RuntimeContext domain model in place
- [ ] Store index ABCs defined
- [ ] OutcomeEvent + LearningIngestionService documented
- [ ] Gen5 quarantined; marketplace marked internal
- [ ] import-linter enforced
- [ ] Lifecycle table single source of truth
- [ ] Architecture score ≥ 92/100 on PQP-6 re-run
- [ ] `PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md` issued

---

## References

- [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md)
- [PHASE5_ARCH_BLUEPRINT.md](../../architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md)
- [PHASE6_SPRINT_PLAN.md](../../architecture/03-integration/PHASE6_SPRINT_PLAN.md)
- [GEN1_3_WIRING_GUIDE.md](../../architecture/03-integration/GEN1_3_WIRING_GUIDE.md)
- [ADR-002 Intelligence Runtime Orchestrator](../../adr/ADR-002-intelligence-runtime-orchestrator.md)

**Target after full remediation (architecture + implementation):** Platform Qualification **≥ 90/100** composite; Phase 6 implementation cleared.
