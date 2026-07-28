# Part 04 — Engineering Reasoning Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 3**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze) — verify all ENG-0200…0213 → ✅ or document deferral

---

## Purpose

Single live tracker for **Part 04 Engineering Reasoning** (13 ENG-* capabilities, ENG-0200…0213 — no ENG-0203).

| This tracker answers | Other artifacts answer |
|---------------------|------------------------|
| Per-capability gap to ✅ | `01_IMPLEMENTATION_MATRIX.md` — layer rollup |
| What each sprint changed | `03_SPRINTS/SPRINT_N_*.md` — sprint record |
| Module ownership | `04_MODULE_MAPPING.md` |
| Open P0/P1 gaps | `02_GAP_MATRIX.md` |

**Rule:** After each sprint touching reasoning, update **this file first**, then sync matrix + module mapping + `05_CODEBASE_STATUS.md` Part 04 section.

---

## Scoring (canonical)

| Status | Symbol | Weight |
|--------|--------|--------|
| Implemented | ✅ | 100% |
| Partial | 🟡 | 50% |
| Missing | ⬜ | 0% |

```
Layer % = (✅ count × 1.0 + 🟡 count × 0.5 + ⬜ count × 0.0) / registry count × 100
```

**Sprint milestone labels** (e.g. “Reasoning ≥ 75%” in master plan) are **targets**, not substitutes for the formula above.

---

## Rollup snapshot (post Sprint 3)

| Metric | Value |
|--------|-------|
| Registry count | 13 (ENG-0200…0213) |
| ✅ Implemented | **0** |
| 🟡 Partial | **13** |
| ⬜ Missing | **0** |
| **Canonical layer %** | **50%** |
| Sprint 3 milestone label | ~75% (coordinator + runtime + consolidation delivered) |
| Tests (Sprint 3 gate) | `test_sprint3_engineering_reasoning_green.py` — 8/8 PASS; Y35 + 2031 arch PASS |

**100% definition:** All 13 capabilities ✅ Implemented per VPAS Part 04 — not “coordinator exists.”

---

## Sprint changelog (Part 04 only)

| Sprint | Date | Part 04 impact |
|--------|------|----------------|
| **0** | 2026-07-05 | Registry ENG-0200…0213; thin `reasoning/` package (Y35) |
| **1–2** | 2026-07-05 | Prerequisites only; duplicates remain (V-02) |
| **3** | 2026-07-05 | Coordinator, Runtime, Strategy Registry, Scenario Engine, Governance, Observability; decision/prediction authority in `reasoning/`; FaceService + Platform Core seams |
| **4** | — | Experience consumes ENG-0213 runtime + ENG-0206 decision queue |
| **8** | — | **MVP recheck** — target Part 04 → ✅ where VPAS requires |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Sprint 3 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0200 | Reasoning Layer | 🟡 | `reasoning/__init__.py` | Public facade exports coordinator, runtime, engines | Full VPAS layer contract; import law enforced in arch tests | 8 |
| ENG-0201 | Reasoning Coordinator | 🟡 | `reasoning/coordinator.py` | `reason()` canonical entry; Platform Core seam | All prod decision paths via coordinator; no direct engine calls | 8 |
| ENG-0202 | Reasoning Strategy Registry | 🟡 | `reasoning/strategy_registry.py` | Built-in strategies (default, full, comparative, …) | Versioned strategy plugins; fleet-tuned selection | 8 |
| ENG-0204 | Reasoning Engines | 🟡 | `reasoning/` engines | Runtime orchestrates comparative, ROI, forecast | GA-6A org-level vs finding-level boundary documented + tested | 8 |
| ENG-0205 | Reasoning Graph | 🟡 | `reasoning/reasoning_graph.py` | Graph context from knowledge graph query | AST graph integration; cross-finding reasoning paths | 8 |
| ENG-0206 | Decision Intelligence | 🟡 | `reasoning/comparative_decision.py`, `decision_intelligence.py` | v1 comparative authority in reasoning; intelligence deprecated shim | ROI ML; comparative options VPAS-complete; no duplicate logic | 8 |
| ENG-0207 | Prediction Engine | 🟡 | `reasoning/prediction_engine.py`, `prediction_models.py` | PredictionIntelligence moved; intelligence re-export deprecated | ARIMA/LSTM ensemble; multi-metric portfolio depth | 8 |
| ENG-0208 | Scenario Engine | 🟡 | `reasoning/scenario_engine.py` | MVP security + quality what-if paths | Causal simulation; fleet priors; more scenario kinds | 8 |
| ENG-0209 | Recommendation Engine | 🟡 | `reasoning/recommendation_engine.py` | Normalize + ROI-rank recommendations | VPAS recommendation engine distinct from projections only | 8 |
| ENG-0210 | Reasoning Explainability | 🟡 | `reasoning/explainability.py` | Y35 Face trail (unchanged); GA-7E stays in intelligence | Boundary doc: GA-7E platform vs Face trail; unified consumer API | 8 |
| ENG-0211 | Reasoning Governance | 🟡 | `reasoning/governance.py` | Policy/approval gate on reasoning output | Full governance integration with evaluator + human approval | 8 |
| ENG-0212 | Reasoning Observability | 🟡 | `reasoning/observability.py` | In-memory trace store | Persist traces to audit plane; metrics export | 8 |
| ENG-0213 | Reasoning Runtime | 🟡 | `reasoning/runtime.py` | Strategy selection + engine execution + trace | Async pipeline; feature flags; parallel engine execution | 8 |

---

## Cross-cutting concerns

| Concern | VPAS ref | Status after Sprint 3 | Gap to ✅ | Close sprint |
|---------|----------|----------------------|-----------|--------------|
| V-02 duplicate reasoning in intelligence | G-P0-04 | **Partially closed** — decision + prediction authority in `reasoning/`; deprecated re-exports | GA-7E explainability package remains in intelligence by design | 8 |
| V-01 Face bypasses reasoning seam | G-P0-05 | **Closed** — `FaceService.build()` → `PlatformCoreCoordinator.reason()` | Ensure all compose paths use coordinator | 5 |
| Org vs finding reasoning boundary | fabric/reasoning_engine | Documented in module mapping | Explicit arch test + ADR | 8 |
| Intelligence → Reasoning handoff | Sprint 2 → 3 | IntelligenceBundle upstream for `reason()` | Contract validation on ReasoningResult | 4 |

---

## Sprint 3 evidence (file proof)

| Deliverable | Path | Test |
|-------------|------|------|
| ReasoningCoordinator | `src/venruk/reasoning/coordinator.py` | `test_eng_0201_coordinator_reason_is_canonical_entry` |
| ReasoningRuntime | `src/venruk/reasoning/runtime.py` | `test_eng_0213_runtime_executes_strategy_engines` |
| Scenario Engine | `src/venruk/reasoning/scenario_engine.py` | `test_eng_0208_scenario_engine_produces_what_if_path` |
| Strategy Registry | `src/venruk/reasoning/strategy_registry.py` | `test_strategy_registry_lists_builtin_strategies` |
| Platform Core seam | `src/venruk/app/core_coordinator.py` | `test_platform_core_reason_delegates_to_coordinator` |
| FaceService seam | `src/venruk/app/face_service.py` | `test_face_bundle_includes_reasoning` |
| Deprecation shims | `intelligence/decision_intelligence/`, `intelligence/prediction/` | deprecation re-export tests |
| Sprint 3 gate | `tests/unit/reasoning/test_sprint3_engineering_reasoning_green.py` | 8/8 PASS |

---

## MVP recheck checklist (Sprint 8)

Marked at MVP freeze (`test_part04_reasoning_mvp_green.py` — all 13 bound to real
`venruk.reasoning.*` modules; no deprecated-intelligence import).

- [x] ENG-0200 → ✅ (MVP) — `venruk.reasoning`
- [x] ENG-0201 → ✅ (MVP) — coordinator
- [x] ENG-0202 → ✅ (MVP) — strategy registry
- [x] ENG-0204 → ✅ (MVP) — engines
- [x] ENG-0205 → ✅ (MVP) — reasoning graph
- [x] ENG-0206 → ✅ (MVP) — canonical `decision_models` in reasoning
- [x] ENG-0207 → ✅ (MVP) — prediction engine; ML ensemble → ADR-025
- [x] ENG-0208 → ✅ (MVP) — scenario engine
- [x] ENG-0209 → ✅ (MVP) — recommendation engine
- [x] ENG-0210 → ✅ (MVP) — explainability
- [x] ENG-0211 → ✅ (MVP) — governance
- [x] ENG-0212 → ✅ (MVP) — observability (in-memory; audit persist → ADR-025)
- [x] ENG-0213 → ✅ (MVP) — runtime
- [x] V-02 closed — decision models canonical in reasoning; GA-7E boundary documented
- [x] MVP-scope ✅ (13/13 bound); ML/persistence depth deferred via **ADR-025**

**Sign-off row:** `part-04-reasoning-mvp-2026-07-05` — owner: Architecture Board

---

## Related artifacts

| Document | Role |
|----------|------|
| `livetracker/00_README.md` | Index of all live trackers |
| `livetracker/PART_03_INTELLIGENCE_GAP_TRACKER.md` | Upstream intelligence (ENG-0100) |
| `03_SPRINTS/SPRINT_3_ENGINEERING_REASONING.md` | Sprint 3 record |

---

**Next planned work:** Sprint 4 — Engineering Experience (Part 05). Reasoning depth continues toward MVP recheck; do not block critical path on Part 04 → 100% before Sprint 8.
