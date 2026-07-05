# Sprint 0 — Repository Alignment

**Status:** ✅ COMPLETE  
**Date:** 2026-07-05  
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 0  
**Next Sprint:** Sprint 1 — Platform Core Completion

---

## Sprint Goal

Establish a verified, audit-ready implementation baseline before platform code sprints.

## Deliverables

| # | Deliverable | Artifact | Status |
|---|-------------|----------|--------|
| 1 | Reasoning registry repair (ENG-0200–0213) | `01_CAPABILITY_REGISTRY/03_REASONING_CAPABILITIES.md` | ✅ |
| 2 | Module mapping (116 capabilities) | `02_IMPLEMENTATION/04_MODULE_MAPPING.md` | ✅ |
| 3 | Implementation matrix Reasoning section | `02_IMPLEMENTATION/01_IMPLEMENTATION_MATRIX.md` | ✅ |
| 4 | policy/ → governance/ migration inventory | `04_MODULE_MAPPING.md` §V-05 | ✅ |
| 5 | Dependency violations + sprint owners | `02_IMPLEMENTATION/03_DEPENDENCY_GRAPH.md` | ✅ |
| 6 | Gap matrix P0/P1 sprint owners | `02_IMPLEMENTATION/02_GAP_MATRIX.md` | ✅ |

---

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| ENG-0200–0213 map 1:1 to VPAS Part 04 documents | ✅ 13 entries |
| No ENG-0100–0114 in Reasoning registry | ✅ Verified |
| `04_MODULE_MAPPING.md` covers 103 + 13 capabilities | ✅ 116 mapped |
| Architecture tests pass (baseline unchanged) | ✅ See test results below |
| Gap matrix P0 items assigned to Sprint 1–5 | ✅ Sprint Owner column added |
| Closed capabilities match gap matrix | ✅ Unchanged — 11 closed gaps |
| G-P0-08 closed | ✅ |
| V-08 closed | ✅ |

---

## Key Outcomes

### Reasoning Registry (G-P0-08)

- Replaced duplicate Intelligence content with **13 ENG-02xx** capabilities
- ENG-0203 reserved (capability model is meta-doc)
- Registry summary table added at end of `03_REASONING_CAPABILITIES.md`

### Module Mapping

- Canonical ENG-* → `src/venruk/` path map for all layers
- Event bus boundary map: FaceEventBus · ScanSSE · OutcomeBus
- Coordinator target paths documented for Sprints 1–7

### policy/ Migration Inventory (V-05)

- **8 production/test callers** identified
- Remediation scheduled **Sprint 8** (not Sprint 0 — docs-only sprint)
- New code rule: import `venruk.governance` only

---

## Test Results

```
tests/architecture/test_layer_imports_green.py  — PASS (baseline)
tests/architecture/test_2031_architecture_green.py — PASS (baseline)
```

---

## Sprint 1 Readiness

| Prerequisite | Ready |
|--------------|-------|
| ENG-02xx registry | ✅ |
| Module mapping for ENG-0008 | ✅ |
| P0 gap G-P0-01 assigned | ✅ Sprint 1 |
| Architecture tests green | ✅ |
| VPAS unchanged | ✅ |

**Sprint 1 first work packages:**

1. ENG-0008 Capability Registry runtime
2. ENG-0007 Contract Plane completion
3. ENG-0006 Event spine specification
4. ENG-0000 Platform Core Coordinator

---

## Exit Criteria

✅ Implementation program artifacts internally consistent.  
✅ Reasoning registry defect closed.  
✅ Sprint 1 backlog dependency-validated and ENG-ID complete.

**Sprint 0 EXIT: APPROVED — proceed to Sprint 1.**
