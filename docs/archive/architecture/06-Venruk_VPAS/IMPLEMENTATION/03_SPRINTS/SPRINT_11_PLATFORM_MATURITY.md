# Sprint 11 — Platform Maturity & Zero-Debt Completion

**Status:** 🟡 PLANNED (kickoff after Gen8 sign-off)  
**Date:** 2026-07-05  
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 11  
**Predecessor:** Sprint 10+ Gen6–Gen8 slices (all ✅)  
**Supersedes deferrals:** ADR-025 Gen5/Gen6 depth items (ratified closure in Phase 11.10)  
**Explicit exclusion:** ENG-0900–0907 (Gen10 program — federated learning remains deferred)

---

## Sprint Goal

Close **every** open partial and missing capability in Parts 01–08 so Venruk reaches
**≥85% canonical ENG depth** (target **≥92%** excluding Gen10) with **zero catalog
drift**, **zero silent deferrals**, and **zero known design flaws** — the same
quality bar as the pre-Sprint 9 MVP alignment pass, but at **VPAS production depth**
not MVP baseline.

> **Quality bar (non-negotiable):** Every in-scope ENG-* resolves to a real,
> importable module, is registered in **both** static catalog and runtime registry,
> is reachable via the layer coordinator, has VPAS-traceable tests, and promotes to
> `implemented` only when VPAS Part acceptance criteria are met — never cosmetic.

---

## Baseline (post Gen8)

| Metric | Current | Sprint 11 target |
|--------|---------|------------------|
| Static catalog depth % | **47.4%** | **≥92%** (108/116 excl. Gen10) |
| Runtime registry depth % | **50.4%** | **= static** (no drift) |
| Catalog ↔ runtime mismatches | **7 false missing** | **0** |
| Genuinely missing (excl. Gen10) | **2** (ENG-0709, ENG-0721) | **0** |
| Partial capabilities | **88** | **≤8** (coordinators + intentional Gen10 only) |
| P2 open gaps | **17** | **0** |
| P3 open gaps | **1** (ENG-0721) | **0** |
| Architecture compliance | ~91% | **≥95%** |
| Import law | PASS | PASS (mandatory gate) |

### Catalog drift to fix (Phase 11.0)

Static `eng_capability_catalog.py` shows `missing` but runtime coordinators
already register these at `partial`:

| ENG ID | Correct module | Layer |
|--------|----------------|-------|
| ENG-0700 | `venruk.engineering_os.coordinator` | OS |
| ENG-0710 | `venruk.engineering_os.capability_runtime` | OS |
| ENG-0712 | `venruk.engineering_os.command_bus` | OS |
| ENG-0714 | `venruk.engineering_os.feature_flags` | OS |
| ENG-0800 | `venruk.enterprise.coordinator` | Enterprise |
| ENG-0808 | `venruk.enterprise.licensing` | Enterprise |
| ENG-0812 | `venruk.enterprise.portfolio` | Enterprise |

---

## Architectural Principles (Sprint 11)

1. **Coordinators are the only production entry points** — no new direct imports
   that bypass layer coordinators (except documented low-level seams).
2. **Static catalog is SSOT for status** — runtime `_register_*_capabilities()` must
   mirror catalog; drift is a P0 defect.
3. **Partial → implemented requires VPAS depth** — MVP binding (module + test) is
   necessary but not sufficient; each promotion needs Part-doc acceptance checklist.
4. **No new technical debt** — circular imports, reasoning-in-presentation, event
   spine cycles, and `venruk.policy` shim must be resolved or formally retired.
5. **Gen6–Gen8 flags remain for rollout** — capabilities promote to `implemented`
   when depth is met; flags control **exposure**, not **maturity**.
6. **Licensing is dual-plane** — ENG-0808 (enterprise entitlement) and ENG-0709
   (OS runtime enforcement) share contracts but own distinct modules; no duplication.
7. **Upgrade Manager composes, never forks** — ENG-0721 orchestrates migrations via
   existing persistence + contract plane; no parallel schema path.

---

## Phase Plan

```mermaid
flowchart TD
    P0[11.0 Catalog Integrity] --> P1[11.1 Missing Bindings]
    P1 --> P2[11.2 Platform Core Depth]
    P2 --> P3[11.3 Intelligence Depth]
    P3 --> P4[11.4 Reasoning Depth]
    P4 --> P5[11.5 Experience Depth]
    P5 --> P6[11.6 Presentation Depth]
    P6 --> P7[11.7 Engineering OS Depth]
    P7 --> P8[11.8 Enterprise Depth]
    P8 --> P9[11.9 Architecture Debt Closure]
    P9 --> P10[11.10 Maturity Certification Gate]
```

**Estimated duration:** 8–12 weeks (single sprint, ten phases).  
**Parallelism:** Phases 11.3–11.4 may overlap after 11.2 gate; 11.7–11.8 sequential.

---

## Phase 11.0 — Catalog Integrity & Registry Truth

**Goal:** Eliminate all static/runtime catalog drift; establish sync CI guard.

| # | Deliverable | Path | Acceptance |
|---|-------------|------|------------|
| 1 | Fix 7 false `missing` entries | `platform/eng_capability_catalog.py` | Status `partial` + correct `module` |
| 2 | Catalog sync test | `tests/architecture/test_catalog_runtime_sync_green.py` | Static == runtime after coordinator init |
| 3 | Registry bootstrap audit | `platform/eng_capability_registry.py` | No orphan registrations |
| 4 | Matrix + mapping refresh | `01_IMPLEMENTATION_MATRIX.md`, `04_MODULE_MAPPING.md` | All 7 entries aligned |
| 5 | Livetracker rollup fix | Part 07 + Part 08 gap trackers | Depth % matches catalog |

**Exit gate:** `test_catalog_runtime_sync_green.py` PASS; zero `missing` for Sprints 6–7 deliverables.

---

## Phase 11.1 — Missing Runtime Bindings

**Goal:** Close the two genuinely missing OS capabilities (excl. Gen10).

### ENG-0709 — Licensing Runtime

| Field | Value |
|-------|-------|
| VPAS | `PART_07_ENGINEERING_OPERATING_SYSTEM/05_LICENSING.md` |
| Module | `engineering_os/licensing_runtime.py` (new) |
| Composes | `enterprise/licensing.py` (ENG-0808), `FeatureFlagsRuntime` (ENG-0714) |
| Coordinator | `EngineeringOSCoordinator.enforce_license()` |
| Contract | `contracts/licensing.py` (extend if needed) |

**Acceptance criteria:**
- [ ] Runtime checks entitlement before CapabilityRuntime invoke for gated ENG IDs
- [ ] Tenant-scoped license cache with TTL; no PII in cache keys
- [ ] `test_eng_0709_licensing_runtime_blocks_unlicensed_invoke` PASS
- [ ] OS coordinator health reports licensing plane status
- [ ] Catalog: `partial` → `implemented` after criteria met

### ENG-0721 — Upgrade Manager

| Field | Value |
|-------|-------|
| VPAS | `PART_07_ENGINEERING_OPERATING_SYSTEM/12_SYSTEM_OPERATIONS.md` |
| Module | `engineering_os/upgrade_manager.py` (new) |
| Flag | `gen6_upgrade_manager` (default OFF until Phase 11.7 sign-off) |
| Composes | Contract plane schema versions, `SnapshotStore`, persistence migrations |

**Acceptance criteria:**
- [ ] `plan_upgrade(from_version, to_version)` returns staged migration graph
- [ ] `execute_upgrade()` is idempotent; rollback hook on failure
- [ ] Pre-upgrade snapshot mandatory (ENG-0005 integration)
- [ ] Audit trail via ENG-0707 trust plane
- [ ] `test_eng_0721_upgrade_manager_staged_migration` PASS
- [ ] No parallel migration framework — uses existing Alembic/store paths
- [ ] Catalog: `missing` → `partial` → `implemented`

**Exit gate:** `tests/unit/sprint11/test_phase11_1_missing_bindings_green.py` PASS.

---

## Phase 11.2 — Platform Core Gen5 Depth (P2)

**Goal:** Promote all Part 02 partials to `implemented`.

| ENG ID | Capability | Current gap | Sprint 11 work | Promotion test |
|--------|------------|-------------|----------------|----------------|
| ENG-0000 | Platform Core Coordinator | Facades incomplete | Full trust/compliance/observability/residency/audit delegation | `test_eng_0000_core_coordinator_full_facade` |
| ENG-0004 | Engineering Memory | Session-only | pgvector continuity, `EngineeringMemoryService` full VPAS §14 | `test_eng_0004_engineering_memory_pgvector` |
| ENG-0006 | Event Bus | Spine/router split | Unified publish/subscribe contract; no OS cycle | `test_eng_0006_event_bus_spine_contract` |
| ENG-0007 | Contract Plane | Schema drift guard partial | Full schema registry + version pinning | `test_eng_0007_contract_plane_schema_registry` |
| ENG-0008 | Capability Registry | Runtime only | Formal API: register, resolve, deprecate, audit | `test_eng_0008_capability_registry_formal_api` |
| ENG-0009 | Plugin Registry | Loader-only | Production registry: signing, version, marketplace hook | `test_eng_0009_plugin_registry_production` |
| ENG-0010 | Scanner Registry | Informal | Formal API + pipeline sync (scanner ↔ compute) | `test_eng_0010_scanner_registry_pipeline_sync` |
| ENG-0011 | Platform Policies | CI policy only | Full policy evaluation engine per VPAS §15 | `test_eng_0011_platform_policies_engine` |

**Exit gate:** `test_part01_part02_hardening_green.py` extended — all Part 02 ENG at `implemented`.

---

## Phase 11.3 — Platform Intelligence Gen5 Depth (P2)

**Goal:** Promote all 15 ENG-01xx from `partial` → `implemented`.

| ENG ID | Priority depth work |
|--------|---------------------|
| ENG-0100 | Coordinator: all 14 domain facades production-ready |
| ENG-0101 | Repository Intelligence VPAS-complete (graph + fingerprint fusion) |
| ENG-0102 | Engineering Intelligence: cross-domain synthesis |
| ENG-0103–0105 | Scanner intelligence: full finding lifecycle + SARIF round-trip |
| ENG-0106 | **P2** Real CI/workflow telemetry (not DORA proxy only) |
| ENG-0107–0108 | Business + Organization: fleet-aware rollups |
| ENG-0109 | **P2** pgvector semantic recall (Memory Intelligence) |
| ENG-0110 | Conversation: multi-turn context with memory session |
| ENG-0111 | AI Intelligence: model routing + cost governance |
| ENG-0112 | Observability: SLO + error budget intelligence |
| ENG-0113 | Policy Intelligence: natural-language policy evaluation |
| ENG-0114 | Capability Intelligence: registry health + gap detection |
| — | Knowledge Graph (VPAS §34): `intelligence/knowledge_graph.py` binds ENG-0101+0109 |
| — | Engineering DNA / Topology (VPAS §35–36): `intelligence/dna.py`, `topology.py` |
| — | FleetPatternAggregator (2031 amend A): `intelligence/fleet_patterns.py` |

**Exit gate:** `test_part03_intelligence_mvp_green.py` → `test_part03_intelligence_production_green.py`.

---

## Phase 11.4 — Engineering Reasoning Gen5 Depth

**Goal:** Promote all 13 ENG-02xx from `partial` → `implemented`.

| ENG ID | Depth work |
|--------|------------|
| ENG-0200 | Layer facade: canonical `reasoning` package surface |
| ENG-0201 | Coordinator: strategy selection + governance gate |
| ENG-0202 | Strategy registry: pluggable strategies with version pins |
| ENG-0204 | Engines: all engine types executable via runtime |
| ENG-0205 | Reasoning graph: **move to `reasoning/graph.py`** (remove intelligence dep) |
| ENG-0206–0209 | Decision/Prediction/Scenario/Recommendation: full VPAS contracts |
| ENG-0210–0212 | Explainability/Governance/Observability: audit + trace IDs |
| ENG-0213 | Runtime: async execution + timeout + cancellation |

**Design flaw fix (mandatory):** ENG-0205 must not import `venruk.intelligence.graph` at
runtime — reasoning owns its graph model (closes reasoning↔intelligence boundary debt).

**Exit gate:** `test_part04_reasoning_production_green.py` — 13/13 `implemented`.

---

## Phase 11.5 — Engineering Experience Gen5 Depth (P2)

| ENG ID | Depth work |
|--------|------------|
| ENG-0300 | Coordinator: all 11 sub-engines via public API |
| ENG-0301–0305 | Context/Intent/Experience/Personalization/Adaptive: VPAS depth |
| ENG-0306 | **P2** Layout Engine: responsive breakpoints, widget grid contracts |
| ENG-0307 | Notification: multi-channel routing (in-app + webhook hooks) |
| ENG-0308–0309 | Workspace memory + navigation: full session model |
| ENG-0310 | **P2** Experience Search: indexed workspace search UI + API |
| ENG-0311 | Experience Analytics: promote Gen6 partial → `implemented` |

**Exit gate:** `test_part05_experience_production_green.py`.

---

## Phase 11.6 — Presentation Platform Gen5–Gen8 Depth (P2)

| ENG ID | Depth work |
|--------|------------|
| ENG-0400 | Presentation Coordinator: sole render entry (retire `face_service` bypass) |
| ENG-0404 | Widget SDK: promote Gen6 → `implemented` (authoring + validation depth) |
| ENG-0405–0406 | Rendering + Export: coordinator-only paths |
| ENG-0407 | **P2** REST API parity: full OpenAPI coverage vs VPAS §08 |
| ENG-0409 | IDE Integration: promote Gen6 → `implemented` (all 3 adapters) |
| ENG-0412 | GitHub PR Renderer: full annotation + check-run integration |
| ENG-0414 | **P2** HTML/PDF: rich PDF export (charts, pagination, metadata) |
| ENG-0415–0417 | Gen7–Gen8 renderers: promote → `implemented` (production payloads) |

**Exit gate:** `test_part06_presentation_production_green.py` + import law PASS.

---

## Phase 11.7 — Engineering OS Gen5 Depth (P2)

| ENG ID | Depth work |
|--------|------------|
| ENG-0700 | OS Coordinator: all sub-runtimes via `operate()` |
| ENG-0701–0708 | Platform/Workflow/Scheduler/Job/Agent/Automation/User/Tenant: OS-only dispatch |
| ENG-0709 | Licensing Runtime (Phase 11.1) → `implemented` |
| ENG-0710–0714 | Capability/Command/Event/Flags: full catalogs + tenant overrides |
| ENG-0715 | **P2** System Configuration Manager: hot-reload + validation |
| ENG-0716 | **P2** API Gateway Runtime: rate limit, auth, route registry |
| ENG-0717 | Cluster Runtime: promote Gen6 → `implemented` |
| ENG-0718 | **P2** Background Services: daemon lifecycle + health probes |
| ENG-0719 | **P2** Operations Manager: runbook automation + incident workflow |
| ENG-0720 | System Health: unified health aggregation |
| ENG-0721 | Upgrade Manager (Phase 11.1) → `implemented` |

**Exit gate:** `test_part07_os_production_green.py` + `test_sprint6_engineering_os_green.py` extended.

---

## Phase 11.8 — Enterprise Platform Gen5 Depth

| ENG ID | Depth work |
|--------|------------|
| ENG-0800 | Enterprise Coordinator: all 15 sub-capabilities |
| ENG-0801–0807 | Organization through Audit: VPAS §01–07 depth |
| ENG-0808 | Licensing Platform: promote + integrate ENG-0709 enforcement |
| ENG-0809 | Capability Packs: promote Gen6 → `implemented` |
| ENG-0810 | Plugin Marketplace: signing + tier gates |
| ENG-0811 | Fleet Management: multi-repo orchestration |
| ENG-0812 | Portfolio Management: promote (materialized store depth) |
| ENG-0813 | Enterprise Analytics: promote Gen6 → `implemented` |
| ENG-0814–0815 | Data Residency + Enterprise Admin: production controls |

**Exit gate:** `test_part08_enterprise_production_green.py`.

---

## Phase 11.9 — Architecture Debt Closure

**Goal:** Zero known design flaws before certification.

| # | Debt item | Resolution | Evidence |
|---|-----------|------------|----------|
| 1 | `venruk.policy` deprecation shim | Remove shim; migrate all callers to `governance/` | `test_no_policy_shim_imports` |
| 2 | ENG-0205 intelligence graph dep | `reasoning/graph.py` canonical | import law + arch test |
| 3 | `face_service` presentation bypass | All render via `PresentationCoordinator` | grep gate in CI |
| 4 | ADR-025 open deferrals | Ratify closure — supersede with ADR-026 | `docs/adr/ADR-026-sprint11-maturity-closure.md` |
| 5 | RemediationStore edge cases | Re-verify latest-record semantics | existing regression test |
| 6 | Event spine ↔ OS cycle guard | Arch test forbids spine→coordinator import | `test_event_spine_layering` |
| 7 | Feature flag defaults audit | Document production-safe defaults per ENG | `FeatureFlagsRuntime` manifest |

**Exit gate:** `test_layer_imports_green.py` + `test_2031_architecture_green.py` + new debt suite PASS.

---

## Phase 11.10 — Maturity Certification Gate

**Goal:** Sign off Parts 01–08 at production depth.

| # | Deliverable | Path |
|---|-------------|------|
| 1 | Sprint 11 gate suite | `tests/architecture/test_sprint11_maturity_green.py` |
| 2 | Updated completion status | `PROGRAM_COMPLETION_STATUS.md` |
| 3 | Gap matrix closure | `02_GAP_MATRIX.md` — P2=0, P3=0 |
| 4 | Codebase status refresh | `05_CODEBASE_STATUS.md` — depth ≥92% |
| 5 | Architecture compliance refresh | `07_ARCHITECTURE_COMPLIANCE.md` — ≥95% |
| 6 | Maturity certification evidence | `evidence/SPRINT_11_MATURITY_CERTIFICATION.md` |
| 7 | Release criteria | `04_RELEASES/MATURITY_RELEASE_CRITERIA.md` |

### Certification checklist

- [ ] Static catalog depth ≥ **92%** (100/108 excl. Gen10)
- [ ] Runtime catalog depth = static (zero drift)
- [ ] P0 = 0, P1 = 0, P2 = 0, P3 = 0
- [ ] All 7 coordinators: production-depth integration tests
- [ ] All Parts 01–08: `test_part{NN}_*_production_green.py` PASS
- [ ] Import law PASS
- [ ] MVP + Sprint 1–10 regression suites PASS
- [ ] No open ADR deferrals for Parts 01–08
- [ ] Gen10 (ENG-0900–0907) documented exclusion with ADR traceability

---

## Per-Layer Depth Targets

| Part | Layer | Before | After (target) |
|------|-------|--------|----------------|
| 02 | Platform Core | 66.7% | **100%** |
| 03 | Intelligence | 50.0% | **≥93%** |
| 04 | Reasoning | 50.0% | **100%** |
| 05 | Experience | 50.0% | **100%** |
| 06 | Presentation | 69.4% | **≥94%** |
| 07 | Engineering OS | 36.4% | **≥95%** |
| 08 | Enterprise | 40.6% | **100%** |
| | **ENG total (excl. Gen10)** | **47.4%** | **≥92%** |

---

## Regression Gates (mandatory every phase)

| Gate | Test module |
|------|-------------|
| Catalog sync | `test_catalog_runtime_sync_green.py` |
| Import law | `test_layer_imports_green.py` |
| 2031 architecture | `test_2031_architecture_green.py` |
| MVP freeze (no regression) | `test_sprint8_mvp_freeze_green.py` |
| Sprint 1–10 gates | `test_sprint{1..10}_*_green.py`, `tests/unit/gen{6,7,8}/` |
| Phase-specific | `tests/unit/sprint11/test_phase11_{N}_*.py` |
| Final maturity | `test_sprint11_maturity_green.py` |

Run: `make test-gate` after every phase merge.

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Scope explosion (88 partials) | Strict phase gates; no phase starts until prior gate PASS |
| pgvector infra dependency | Abstract `MemoryBackend` — SQLite fallback for tests, Postgres for prod |
| Licensing dual-plane confusion | Shared `contracts/licensing.py`; distinct OS vs Enterprise modules |
| Upgrade Manager data loss | Mandatory pre-upgrade snapshot; idempotent stages; rollback tests |
| Gen6 flags block promotion | Flags gate **invocation** not **maturity**; depth met = `implemented` |
| Reasoning graph migration breaks consumers | Deprecation re-export for one release window in `intelligence/graph.py` |

---

## Exit Criteria (Sprint 11 complete)

1. All phases 11.0–11.10 signed off with test evidence.
2. Canonical ENG depth ≥ **92%** excluding Gen10.
3. Catalog sync CI guard permanent.
4. ADR-026 ratifies closure of ADR-025 deferrals.
5. `PROGRAM_COMPLETION_STATUS.md` updated.
6. Venruk is **strong** — no compromises, no silent gaps, no known design debt.

**Next program:** Gen10 Future Evolution (ENG-0900–0907) — separate program charter;
federated learning (ENG-0904) remains explicitly excluded until governance model approved.

---

*Sprint 11 is the maturity sprint. MVP proved the architecture works; Sprint 11
proves Venruk is production-grade at VPAS depth.*
