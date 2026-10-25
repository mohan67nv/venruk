# Venruk Comprehensive Codebase Audit — Updated Status Report

**Post Sprint 10 · Pre Sprint 11**

**Audit date:** 2026-07-05  
**Branch:** `dev`  
**Commit:** `afb676d` — Add Gen8 Mobile Renderer and publish VPAS program completion status.  
**Context:** Sprints 0–10 complete · MVP certified · Sprint 11 planned  
**Method:** Read-only audit — codebase, tests, and VPAS cross-reference (no code changes)

---

## EXECUTIVE SUMMARY

The coordinator chain is **healthy and importable** end-to-end; `tests/architecture/test_sprint8_mvp_freeze_green.py` **PASS** (7 tests). MVP scan → workspace → intelligence → reasoning → experience → presentation works in-process; `venruk scan .` completed successfully on this repo (grade **C / 72.7**, review **block**, 31 findings).

**Partial:** static ENG catalog drift (7 false-missing entries), P2 depth (memory pgvector, delivery CI telemetry, OS config/gateway/background), legacy BFF route bypassing `PresentationCoordinator`, reasoning-graph intelligence import (ENG-0205).

**Missing:** `engineering_os/licensing_runtime.py` (ENG-0709), `engineering_os/upgrade_manager.py` (ENG-0721).

**Biggest gap:** catalog/runtime divergence + P2 production depth (~52% architecture maturity per executive reporting).

**Most urgent Sprint 11 action:** **Phase 11.0 catalog sync** (7 drift entries) then **Phase 11.1** ENG-0709/0721 implementation.

---

## SECTION-BY-SECTION STATUS

### SECTION 1 — Coordinator chain health

| Coordinator | Path | Importable | Registered in PlatformCoreCoordinator | Gate test | Status |
|---|---|---|---|---|---|
| **PlatformCoreCoordinator** (ENG-0000) | `src/venruk/app/core_coordinator.py` | ✅ | Self; registers ENG-0000–0011 on init | `tests/architecture/test_sprint8_mvp_freeze_green.py` (`test_mvp_all_seven_coordinators_registered`, `test_mvp_end_to_end_platform_pipeline`) | **PASS** |
| **FoundationCoordinator** | `src/venruk/foundation/coordinator.py` | ✅ | ✅ via `core.foundation` property (lines 122–125); **not** in sprint-8 ENG-ID list | `tests/unit/platform/test_part01_part02_hardening_green.py::test_fnd_0001_core_foundation_seam` | **PASS** |
| **IntelligenceCoordinator** (ENG-0100) | `src/venruk/intelligence/coordinator.py` | ✅ | ✅ `core.intelligence_coordinator` / `derive_intelligence()` | `tests/unit/platform/test_sprint2_platform_intelligence_green.py` + sprint8 | **PASS** |
| **ReasoningCoordinator** (ENG-0201) | `src/venruk/reasoning/coordinator.py` | ✅ | ✅ `core.reasoning_coordinator` / `reason()` | `tests/unit/reasoning/test_sprint3_engineering_reasoning_green.py` + sprint8 | **PASS** |
| **ExperienceCoordinator** (ENG-0300) | `src/venruk/experience/coordinator.py` | ✅ | ✅ `core.experience_coordinator` / `compose_experience()` | `tests/unit/experience/test_sprint4_engineering_experience_green.py` + sprint8 | **PASS** |
| **PresentationCoordinator** (ENG-0400) | `src/venruk/presentation/coordinator.py` | ✅ | ✅ `core.present()` | `tests/unit/presentation/test_sprint5_presentation_platform_green.py` + sprint8 | **PASS** |
| **EngineeringOSCoordinator** (ENG-0700) | `src/venruk/engineering_os/coordinator.py` | ✅ | ✅ `core.operate()` / `invoke_os_capability()` | `tests/unit/engineering_os/test_sprint6_engineering_os_green.py` + sprint8 | **PASS** |
| **EnterpriseCoordinator** (ENG-0800) | `src/venruk/enterprise/coordinator.py` | ✅ | ✅ `core.manage_enterprise()` | `tests/unit/enterprise/test_sprint7_enterprise_platform_green.py` + sprint8 | **PASS** |

**Sprint 8 gate:** `tests/architecture/test_sprint8_mvp_freeze_green.py` — **PASS** (7/7).

**Verdict:** Coordinator chain **healthy**.

---

### SECTION 2 — Sprint 11 Phase 11.0 catalog drift (7 entries)

Static catalog (`src/venruk/platform/eng_capability_catalog.py`) hardcodes `status="missing"`, `module=""`. Runtime registry updates when coordinators initialize.

| ENG | Runtime file | Importable | Static = missing / Runtime = partial cause |
|---|---|---|---|
| **ENG-0700** | `src/venruk/engineering_os/coordinator.py` | ✅ | Static catalog line 234; runtime set in `EngineeringOSCoordinator._register_os_capabilities()` line 61 |
| **ENG-0710** | `src/venruk/engineering_os/capability_runtime.py` | ✅ | Static line 244; runtime line 69 |
| **ENG-0712** | `src/venruk/engineering_os/command_bus.py` | ✅ | Static line 246; runtime line 71 |
| **ENG-0714** | `src/venruk/engineering_os/feature_flags.py` | ✅ | Static line 248; runtime line 73 |
| **ENG-0800** | `src/venruk/enterprise/coordinator.py` | ✅ | Static line 257; runtime set in `EnterpriseCoordinator._register_enterprise_capabilities()` |
| **ENG-0808** | `src/venruk/enterprise/licensing.py` | ✅ | Static line 265; runtime registers `venruk.enterprise.licensing` |
| **ENG-0812** | `src/venruk/enterprise/portfolio.py` | ✅ | Static line 269; runtime registers `venruk.enterprise.portfolio` |

**Fix required:** sync static `eng_capability_catalog.py` → `partial` + module paths (Sprint 11 Phase 11.0). No runtime code missing for these seven.

---

### SECTION 3 — Genuinely missing (Sprint 11 Phase 11.1)

| Capability | Expected path | Status |
|---|---|---|
| **ENG-0709 Licensing Runtime** | `src/venruk/engineering_os/licensing_runtime.py` | **MISSING ❌** — 0 files found |
| **ENG-0721 Upgrade Manager** | `src/venruk/engineering_os/upgrade_manager.py` | **MISSING ❌** — 0 files found |

**Scaffolding to build on:**

- `src/venruk/enterprise/licensing.py` (ENG-0808, tier-aligned entitlements)
- `src/venruk/saas/control_plane.py` (ENG-0708, tenant provisioning)
- `src/venruk/platform/tier_gate.py` (`TierFeatureGate`)
- `src/venruk/engineering_os/feature_flags.py` (ENG-0714)
- `src/venruk/engineering_os/coordinator.py` (dispatch/invoke seams)
- CLI `venruk db upgrade` (`src/venruk/cli/app.py`) — Alembic only, not ENG-0721

---

### SECTION 4 — Product capabilities (Sprint 9)

| PC | Module path | E2E behavior | Coordinator integration | Tests |
|---|---|---|---|---|
| **PC-01 Engineering Identity** | `src/venruk/product/identity/facade.py` | Derives identity from workspace + `IntelligenceCoordinator` + memory sessions; share card | ✅ via `PlatformCoreCoordinator` | `tests/unit/product/test_sprint9_product_foundation_green.py::test_pc01_identity_grounded_in_evidence` — **PASS** |
| **PC-02 Engineering Voice** | `src/venruk/product/voice/narrative_engine.py` | GuardrailPipeline → LLMFormatter; evidence-only narratives | ✅ `_core.derive_intelligence()` for executive summary | `test_pc02_narrative_preserves_facts`, `test_pc02_executive_summary_professional` — **PASS** |
| **PC-03 AI Fix Agent** | `src/venruk/product/fix_agent/facade.py` | plan → generate → governance → human approval → apply via CommandBus | ✅ `core.reason()`, `core.operate()` | `tests/unit/product/test_sprint9_fix_agent_green.py` (8 tests) — **PASS** |
| **PC-04 Engineering Copilot** | `src/venruk/product/copilot/facade.py` | CopilotKernel + grounding metadata; explain uses intelligence/reasoning | ✅ `core.derive_intelligence()` / `core.reason()` on explain paths | `tests/unit/product/test_sprint9_copilot_green.py` — **PASS** |
| **PC-05 Enterprise Features** | `src/venruk/product/enterprise/facade.py` | Scorecard, portfolio, license via `EnterpriseCoordinator` | ✅ delegates to ENG-0800 | `tests/unit/product/test_sprint9_enterprise_delight_green.py::test_pc05_*` — **PASS** |
| **DDE Developer Delight Engine** | `src/venruk/product/delight/guardrails.py`, `runtime.py`, `engines.py` | §67 guardrail pipeline (evidence → confidence → policy → privacy → audience → tone → safety); roast/wrapped/compliment | Uses PC-01 identity; v1 delight routes | `test_dde_roast_grounded_*`, `test_dde_disabled_experience_blocked` — **PASS** |

**Integration gap:** Dashboard **Engineering Brief widget** is **not** fed by PC-02; it comes from `src/venruk/projections/batch_a.py::_engineering_brief_payload`. PC-02 serves `/v1/api/product/voice/*` routes in `v1_routes.py`.

---

### SECTION 5 — Engineering Memory (ENG-0004)

| Check | Status |
|---|---|
| `engineering/memory/` | **MISSING ❌** |
| `intelligence/memory/` | **EXISTS ✅** — 11 files (`store.py`, `graph.py`, `similarity.py`, etc.) |
| pgvector in `pyproject.toml` | **MISSING ❌** — not listed as dependency |
| PostgreSQL/pgvector connected | **PARTIAL ⚠️** — `src/venruk/intelligence/memory_factory.py` selects `PgvectorEngineeringMemoryStore` when `DATABASE_URL` set; default path uses JSONL via `EngineeringMemoryService` (`src/venruk/platform/engineering_memory_service.py`, 41 lines) |
| Semantic recall | **PARTIAL ⚠️** — `src/venruk/intelligence/pgvector_memory.py` + `tests/unit/intelligence/test_pgvector_memory_p6_12.py` **PASS**; CI uses SQLite stand-in, extension probe on real Postgres |
| **FleetPatternAggregator** | **EXISTS ✅** — `src/venruk/intelligence/fleet_pattern_aggregator.py`; wired in `IntelligenceCoordinator` (not `platform/analytics_core.py`, which is Gen6 analytics) |

**Verdict:** Session continuity **works**; full pgvector production memory **deferred** (ADR-025, Sprint 11 P2).

---

### SECTION 6 — Event spine

| Component | Path | Handles | Gaps |
|---|---|---|---|
| **FaceEventBus** | `src/venruk/contracts/event_bus.py` | `SNAPSHOT_PERSISTED`, `INTELLIGENCE_DERIVED` → cache invalidation; `PROJECTION_BUILT` → no-op | No workspace-patch invalidation |
| **ScanSSE** | `src/venruk/platform/sse.py` | `ScanEventBroadcaster`, `PatchEventBroadcaster` (tenant queues) | In-process only; HTTP wiring in `tests/unit/dashboard/test_patch_sse_p6_10.py` **PASS** |
| **OutcomeEventBus** | `src/venruk/platform/event_bus.py` | Thread-safe pub/sub for `OutcomeEvent` (fleet/billing/analytics ingestion) | No external queue adapter (MRP-08 note) |
| **OSEventRouter** (ENG-0713) | `src/venruk/engineering_os/event_router.py` | Routes face + outcome via spine; audit history | Scan SSE referenced in `unified_buses()` but not routed in `route_*` methods |
| **EventSpineRouter** (ENG-0006) | `src/venruk/platform/event_spine.py` | Maps FACE / SCAN_SSE / OUTCOME bus modules | **EXISTS ✅**; scan SSE is boundary reference only |

**Verdict:** Event spine **wired/partial** — face + outcome live; OS router audit trail live; scan SSE in-process.

---

### SECTION 7 — Gen6/7/8 feature flags

All defaults **OFF** in `src/venruk/engineering_os/feature_flags.py` lines 33–40.

| Flag | Module | Default | Clean ON | Tests |
|---|---|---|---|---|
| `gen6_analytics` | `experience/analytics.py`, `enterprise/analytics.py` | OFF | ✅ env `VENRUK_FF_GEN6_ANALYTICS=1` | 8 tests in `test_gen6_analytics_green.py` |
| `gen6_widget_sdk` | `projections/widget_sdk.py` | OFF | ✅ | 10 tests |
| `gen6_ide_integration` | `integrations/ide_integration.py` | OFF | ✅ | 14 tests |
| `gen6_cluster_runtime` | `engineering_os/cluster_runtime.py` | OFF | ✅ | 9 tests |
| `gen6_capability_packs` | `enterprise/capability_packs.py` | OFF | ✅ | 10 tests |
| `gen7_slack_teams_renderer` | `presentation/renderers/slack_teams.py` | OFF | ✅ | 7 tests |
| `gen7_wallboard_renderer` | `presentation/renderers/wallboard.py` | OFF | ✅ | 7 tests |
| `gen8_mobile_renderer` | `presentation/renderers/mobile.py` | OFF | ✅ | 11 tests |

**Gen6/7/8 suites:** **76 tests collected** (51+14+11), **all PASS** (exit 0).

---

### SECTION 8 — Web dashboard ↔ coordinator chain

| Check | Finding |
|---|---|
| API route files | **Both:** `src/venruk/dashboard/server.py` (legacy) and `src/venruk/dashboard/v1_routes.py` (canonical v1) |
| Next.js shell | Uses `/v1/api/workspace/view/*` per `dashboard/web/src/lib/view-routes.ts` |
| v1 route handler | **✅ CORRECT** — `v1_routes.py:254` calls `_presentation.render_view()` (`PresentationCoordinator`) |
| Legacy route | **⚠️ VIOLATION** — `server.py:373–414` calls `FaceService().build()` + `FaceService().render_view_with_cache_status()` directly |
| TierFeatureGate | **✅** applied in both paths (`server.py:404–410`, `PresentationCoordinator` line 90, `v1_routes.py` tenant headers) |
| Adaptive composition | **✅** via `ExperienceCoordinator.compose()` when Business/Enterprise tier (`presentation/coordinator.py:146–169`) |
| Latency GET `/api/workspace/view/{kind}` | **Not measured on this repo root.** Closest gate: `tests/performance/test_compose_latency_p6_10.py::test_adaptive_compose_p95_under_500ms` — adaptive compose **p95 < 500ms** on fixture repo. `test_api_latency_mrp10.py` covers `/health` and `/scans/latest`, not workspace view. |

---

### SECTION 9 — Engineering Voice / Brief

| Question | Answer |
|---|---|
| Does Voice Engine produce Morning/Night Brief on dashboard? | **No.** Dashboard brief = `projections/batch_a.py::_engineering_brief_payload` → `engineering-brief` widget. PC-02 = separate product API. |
| ReasoningCoordinator or Intelligence? | Brief widget: projection/intelligence merge. PC-02: `IntelligenceCoordinator` via `_core.derive_intelligence()`. |
| Every sentence grounded? | Brief widget: rule-based from workspace/decision queue. PC-02: guardrail-enforced facts. |
| Time-of-day labels | **✅** Server UTC kicker in `batch_a.py:256–268`; client overlay in `dashboard/web/src/lib/time-aware-kicker.ts` ("Morning brief" / "Night brief") |
| Sample live brief (this repo, 2026-07-05 ~19:35 UTC) | **kicker:** `Evening brief` · **headline:** `This morning, venruk has 9 critical findings that require immediate attention before release.` · **narrative:** `…That matters because risk is critical and repository health is C (73/100). Fix Code Injection — __import__() with dynamic expression — effort MEDIUM · confidence high` |

**Note:** Opening says "This morning" while kicker says "Evening brief" — template/time mismatch in `batch_a.py`.

---

### SECTION 10 — P2 depth gaps (18 items)

| # | Item | Status | Path / evidence |
|---|---|---|---|
| 1 | Engineering Memory full (ENG-0004) | **PARTIAL ⚠️** | JSONL session: `platform/engineering_memory_service.py`; pgvector: `intelligence/pgvector_memory.py` (DATABASE_URL-gated) |
| 2 | Scanner Registry (ENG-0010) | **PARTIAL ⚠️** | `scanners/registry.py` (93 lines) |
| 3 | Plugin Registry (ENG-0009) | **PARTIAL ⚠️** | `plugins/platform_registry.py` (94 lines) — not `platform/plugin_registry.py` |
| 4 | Repository Intelligence (ENG-0101) | **PARTIAL ⚠️** | `intelligence/services/repository.py`, `intelligence/repository/engine.py` |
| 5 | Knowledge Graph §34 | **PARTIAL ⚠️** | `intelligence/graph.py`, `intelligence/knowledge_graph_query.py` |
| 6 | Engineering DNA / Topology §35-36 | **PARTIAL ⚠️** | `intelligence/repository/dna.py`, `intelligence/dna_topology.py` |
| 7 | Delivery Intelligence (ENG-0106) | **PARTIAL ⚠️** | `intelligence/domains/delivery.py` — DORA via `DORAExporter`; no live CI telemetry feed |
| 8 | Layout Engine (ENG-0306) | **PARTIAL ⚠️** | `experience/layout_engine.py` (135 lines) — not `experience/layout.py` |
| 9 | Experience Search (ENG-0310) | **PARTIAL ⚠️** | `experience/search.py` (28 lines) |
| 10 | Integration API parity (ENG-0407) | **PARTIAL ⚠️** | Routes in `dashboard/v1_routes.py`; **no OpenAPI spec file** in repo |
| 11 | PDF export (ENG-0414) | **PARTIAL ⚠️** | `reports/scan_report_renderer.py`; `test_v1_pdf_export_route` confirms `%PDF` bytes — baseline, not rich VPAS PDF |
| 12 | Feature flags runtime (ENG-0714) | **PARTIAL ⚠️** | `engineering_os/feature_flags.py` — tenant overrides deferred (line 45) |
| 13 | System config manager (ENG-0715) | **MISSING ❌** | `engineering_os/config.py` absent |
| 14 | API gateway runtime (ENG-0716) | **MISSING ❌** | `engineering_os/api_gateway.py` absent |
| 15 | Background services (ENG-0718) | **MISSING ❌** | `engineering_os/background.py` absent |
| 16 | Operations manager (ENG-0719) | **PARTIAL ⚠️** | `engineering_os/operations.py` (31 lines) |
| 17 | Enterprise analytics (ENG-0813) | **PARTIAL ⚠️** | `enterprise/analytics.py` — Gen6 flag-gated |
| 18 | FleetPatternAggregator | **EXISTS ✅** | `intelligence/fleet_pattern_aggregator.py` |

---

### SECTION 11 — Architecture violations

| Check | Result |
|---|---|
| `tests/architecture/test_layer_imports_green.py` | **PASS** (4 tests) |
| `tests/architecture/test_2031_architecture_green.py` | **PASS** |
| `tests/architecture/test_sprint8_mvp_freeze_green.py` | **PASS** |
| **venruk.policy shim (ADR-025/009)** | **Still present** — `src/venruk/policy/__init__.py`, `policy/engine.py`, `policy/natural_language.py` emit `DeprecationWarning` |
| **Reasoning graph boundary** | **Still open** — `reasoning/reasoning_graph.py:7` imports `intelligence.knowledge_graph_query`; Sprint 11 targets `reasoning/graph.py` canonical |
| **face_service bypass in presentation** | **Still present** — `PresentationCoordinator` wraps `FaceService` (`presentation/coordinator.py:88`); legacy `dashboard/server.py:393–414` bypasses coordinator entirely |
| **decision_intelligence.models re-export shim** | **Still present** — `intelligence/decision_intelligence/__init__.py` re-exports from `reasoning/` with deprecation warning |

**Import law:** **PASS**. Known debt items above remain **open** (documented, not gate-breaking).

---

### SECTION 12 — Full test suite status

**Command:** `uv run pytest $(scripts/ci/read_paths.py test-gate-paths.txt)` (217 test files)

| Metric | Count |
|---|---|
| **Total tests** | **1226** |
| **Passing** | **1219** |
| **Failing** | **1** |
| **Skipped** | **4** |
| **XFAIL** | **2** (expected red tests in `test_v1_ci_gate_analysis_complete.py`) |

**Failing test:**

- `tests/unit/workspace/test_workspace_cache_mrp09.py::test_workspace_service_uses_cache`
- Error: `TypeError: Object of type MagicMock is not JSON serializable` in `record_workspace_session` → `engineering_memory_bridge.py:34`

**Sprint gate modules (S0–S10):** All dedicated gate files **PASS** when run together (exit 0), including `test_face_s10_green.py`, sprint1–7, sprint9 product suite, sprint8 freeze.

**Architecture subset:** 47 tests **PASS**.

---

### SECTION 13 — Live end-to-end flows

**Flow 1 — Scan → dashboard**

- `uv run venruk scan . --format json` — **✅ completed**; snapshot `snapshot.fc3b047448f406b0`, workspace grade **C (72.7)**, review **block**, 31 findings.
- Pipeline stages (discovery → scanning → correlation → graph → enrichment → risk) executed with cache hit (2533 cached findings).
- Dashboard data path: workspace → intelligence → reasoning → `ProjectionBuilder` → `engineering-brief` widget. Verified via `build_engineering_projection()` + `_engineering_brief_payload()`.
- **Engineering Brief shows:** 9 critical findings headline, next action on Code Injection finding, grade C (73/100), Decision Queue items.

**Flow 2 — AI Fix Agent**

- `FixAgentService` (`product/fix_agent/facade.py`) — plan/generate/apply with **mandatory human approval** and governance gate.
- Tests: `test_pc03_apply_blocks_unapproved_remediation`, `test_pc03_apply_forbidden_when_governance_blocks` — **PASS**.
- **Does not** auto-open PR in test suite; generates remediation via `fixes/autonomous.py` in `awaiting_approval` state.
- CLI: `venruk fix` registered in `cli/app.py`.

**Flow 3 — Engineering Copilot**

- `CopilotService` + `venruk copilot` / `venruk ask` CLI.
- Tests: `test_pc04_explain_grounded_facts_and_recommendations`, `test_pc04_chat_uses_kernel_without_inventing` — **PASS** (`grounded=True`, evidence citations required).
- Kernel path may answer without snapshot when no workspace loaded; product `explain()` path enforces intelligence/reasoning grounding.

---

### SECTION 14 — Repository metrics

| Metric | Value |
|---|---|
| Python files under `src/venruk/` | **847** |
| Top-level packages under `src/venruk/` | **50** |
| `intelligence/` Python files | **166** |
| Largest package by file count | **`intelligence/`** (166 files) |
| Largest single files (>500 lines) | `intelligence/fix_agent.py` (1204), `intelligence/copilot_context.py` (1171), `intelligence/reachability_analyzer.py` (1039), `dashboard/v1_routes.py` (1036), `learning/engines.py` (969), `dashboard/server.py` (929), `projections/batch_a.py` (920) |
| `venruk.policy` shim | **EXISTS** — `src/venruk/policy/` |
| `intelligence/evolution/` | **EXISTS** — 6 files; full `EvolutionEngine` in `evolution/engine.py` (377 lines); gated by `intelligence_evolution` flag (Gen10/future path) |
| Git branch | **`dev`** |
| Last commit | **`afb676d`** — Add Gen8 Mobile Renderer and publish VPAS program completion status. |
| Uncommitted changes | **Yes** — extensive doc edits under `docs/Venruk_VPAS/`, store JSONL mutations under `.venruk/store/`, plus untracked docs |

---

## TOP 10 PRIORITY GAPS FOR SPRINT 11

1. **Catalog sync (Phase 11.0)** — 7 false-missing ENG entries in `eng_capability_catalog.py` (**ENG-0700, 0710, 0712, 0714, 0800, 0808, 0812**)
2. **ENG-0709 Licensing Runtime** — `engineering_os/licensing_runtime.py` **absent**
3. **ENG-0721 Upgrade Manager** — `engineering_os/upgrade_manager.py` **absent**
4. **ENG-0004 pgvector memory production depth** — JSONL default; pgvector only with `DATABASE_URL`
5. **ENG-0715/0716/0718** — config, API gateway, background services **missing**
6. **ENG-0205 reasoning graph boundary** — intelligence import in `reasoning/reasoning_graph.py`
7. **Legacy BFF bypass** — `dashboard/server.py` `/api/workspace/view/{kind}` skips `PresentationCoordinator`
8. **ENG-0106 delivery CI telemetry** — DORA exporter only, no live CI feed
9. **ENG-0407 OpenAPI parity** — v1 routes exist; no OpenAPI artifact
10. **Test regression** — `test_workspace_service_uses_cache` **FAIL** (memory bridge JSON serialization)

---

## ARCHITECTURAL HEALTH VERDICT

| Dimension | Verdict |
|---|---|
| **Import law** | **PASS** |
| **Coordinator chain** | **Healthy** — all 8 coordinators importable; sprint8 freeze **PASS** |
| **Event spine** | **Wired/partial** — face + outcome + OS router live; scan SSE in-process |
| **Test gates** | **1 failure** at `test_workspace_cache_mrp09.py`; otherwise **1219/1226 pass**; sprint/architecture gates **green** |

---

## WHAT CAN SHIP TODAY

**Production-ready now:**

- MVP scan → workspace → intelligence → reasoning → experience → presentation pipeline
- All 8 coordinators + PlatformCoreCoordinator seams
- Next.js dashboard via `/v1/api/workspace/view/*` through `PresentationCoordinator`
- Sprint 0–10 gate suites (except unrelated cache test failure)
- Product layer PC-01–PC-05 + DDE (feature-flagged, tests green)
- Gen6/7/8 flag-gated slices (default OFF, 76 tests pass)
- MVP PDF export baseline (`/v1/api/workspace/report/export`)
- FleetPatternAggregator, session engineering memory (JSONL)
- `venruk scan`, `venruk copilot`/`venruk ask`, `venruk fix` (governance-gated)

**Needs Sprint 11 before production-depth ship:**

- Catalog/static registry sync (Phase 11.0)
- ENG-0709 Licensing Runtime, ENG-0721 Upgrade Manager
- Full pgvector engineering memory (ENG-0004/0109)
- ENG-0715, ENG-0716, ENG-0718 modules
- P2 depth promotions (scanner/plugin registries, delivery CI telemetry, rich PDF, OpenAPI)
- Reasoning graph canonical move (ENG-0205)
- Legacy `/api/workspace/view/*` coordinator compliance
- Fix `test_workspace_service_uses_cache` regression

---

## Related documents

| Document | Path |
|---|---|
| Repository audit workflow | `docs/Venruk_VPAS/IMPLEMENTATION/02_IMPLEMENTATION/10_CURSOR_REPOSITORY_AUDIT.md` |
| Gap matrix | `docs/Venruk_VPAS/IMPLEMENTATION/02_IMPLEMENTATION/02_GAP_MATRIX.md` |
| Sprint 11 plan | `docs/Venruk_VPAS/IMPLEMENTATION/03_SPRINTS/SPRINT_11_PLATFORM_MATURITY.md` |
| Executive reporting | `docs/Venruk_VPAS/IMPLEMENTATION/03_EXECUTIVE_REPORTING/` |
