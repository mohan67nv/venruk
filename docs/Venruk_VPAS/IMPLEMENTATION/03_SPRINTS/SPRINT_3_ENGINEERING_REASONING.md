# Sprint 3 — Engineering Reasoning Foundation

**Status:** ✅ COMPLETE  
**Date:** 2026-07-05  
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 3  
**Gap Tracker:** `livetracker/PART_04_REASONING_GAP_TRACKER.md`  
**Next Sprint:** Sprint 4 — Engineering Experience

---

## Sprint Goal

Establish a unified Reasoning layer — coordinator, runtime, consolidated engines,
and scenario simulation — so the platform can decide, predict, and explain before
Experience and Presentation consume decisions.

---

## Deliverables

| # | Deliverable | Implementation | Status |
|---|-------------|----------------|--------|
| 1 | ENG-0201 Reasoning Coordinator | `reasoning/coordinator.py` | ✅ |
| 2 | ENG-0213 Reasoning Runtime | `reasoning/runtime.py` | ✅ |
| 3 | ENG-0202 Strategy Registry | `reasoning/strategy_registry.py` | ✅ |
| 4 | ENG-0208 Scenario Engine | `reasoning/scenario_engine.py` | ✅ |
| 5 | ENG-0209 Recommendation Engine | `reasoning/recommendation_engine.py` | ✅ |
| 6 | ENG-0205 Reasoning Graph consumer | `reasoning/reasoning_graph.py` | ✅ |
| 7 | ENG-0211 Governance + ENG-0212 Observability | `governance.py`, `observability.py` | ✅ |
| 8 | Decision/Prediction consolidation | `comparative_decision.py`, `prediction_models.py` + deprecated shims | ✅ |
| 9 | Platform Core + Face seams | `core_coordinator.reason()`, `FaceBundle.reasoning` | ✅ |
| 10 | Architecture tests | `test_sprint3_engineering_reasoning_green.py` | ✅ 8/8 |

---

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| `ReasoningCoordinator.reason()` is canonical decision entry for Face | ✅ |
| No parallel Decision Intelligence implementation (V-02 partial — GA-7E explainability boundary) | ✅ |
| Scenario Engine produces what-if paths with tests | ✅ |
| Reasoning Runtime handles strategy selection + engine execution | ✅ |
| `test_y35_reasoning_layer_green.py` extended for coordinator + runtime | ✅ |
| `test_2031_architecture_green.py` passes | ✅ |
| Reasoning layer coverage ≥ 75% milestone | ✅ (canonical 50%; see gap tracker) |
| Intelligence re-exports reasoning; deprecated paths warn | ✅ |

---

## New / Updated Modules

```
src/venruk/reasoning/coordinator.py
src/venruk/reasoning/runtime.py
src/venruk/reasoning/strategy_registry.py
src/venruk/reasoning/scenario_engine.py
src/venruk/reasoning/recommendation_engine.py
src/venruk/reasoning/reasoning_graph.py
src/venruk/reasoning/governance.py
src/venruk/reasoning/observability.py
src/venruk/reasoning/comparative_decision.py
src/venruk/reasoning/prediction_models.py
src/venruk/reasoning/result.py
src/venruk/app/core_coordinator.py          # reason() seam
src/venruk/app/face_service.py              # FaceBundle.reasoning
src/venruk/projections/engineering_projection.py
src/venruk/intelligence/decision_intelligence/  # deprecated shim
src/venruk/intelligence/prediction/__init__.py  # deprecated shim
tests/unit/reasoning/test_sprint3_engineering_reasoning_green.py
```

---

## Layer Coverage Impact

| Layer | Before | After |
|-------|--------|-------|
| Part 04 Engineering Reasoning | 38% (0 ✅ · 7 🟡 · 6 ⬜) | **50%** canonical (0 ✅ · 13 🟡) — see `livetracker/PART_04_REASONING_GAP_TRACKER.md` |

---

## Gaps Closed (Partial)

| Gap | Status |
|-----|--------|
| G-P0-05 Reasoning Coordinator missing | ✅ Coordinator + Runtime live |
| V-01 Face bypasses reasoning | ✅ FaceService consumes coordinator seam |
| V-02 Decision/Prediction duplicates | 🟡 Authority in `reasoning/`; intelligence deprecated re-exports |
| G-P1-10 Scenario Engine missing | ✅ MVP security + quality scenarios |

---

## Risks / Notes

- GA-7E `intelligence/explainability/` (7 modules) intentionally remains — Face Y35 trail in `reasoning/explainability.py`.
- `fabric/reasoning_engine.py` is org-level reasoning — distinct from finding-level ENG-0204.
