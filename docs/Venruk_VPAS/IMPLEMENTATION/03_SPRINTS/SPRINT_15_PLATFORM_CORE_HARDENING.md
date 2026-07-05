# Sprint 1.5 — Platform Core Hardening

**Status:** ✅ COMPLETE  
**Date:** 2026-07-05  
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` (between Sprint 1 and Sprint 2)  
**Next Sprint:** Sprint 2 — Platform Intelligence Completion

---

## Sprint Goal

Strengthen Platform Core partials (ENG-0000, ENG-0007, ENG-0008) and establish the
production intelligence derivation seam (ENG-0100) before full Intelligence sprint work.

---

## Deliverables

| # | Deliverable | Implementation | Status |
|---|-------------|----------------|--------|
| 1 | ENG-0008 full 116-capability catalog | `platform/eng_capability_catalog.py` Parts 05–09 | ✅ |
| 2 | ENG-0008 intelligence registration API | `EngCapabilityRegistry.register_intelligence_capabilities()` | ✅ |
| 3 | ENG-0100 Intelligence Coordinator | `intelligence/coordinator.py` | ✅ |
| 4 | ENG-0007 IntelligenceBundle contract | `contracts/intelligence_bundle.py` | ✅ |
| 5 | ENG-0000 intelligence derivation seam | `PlatformCoreCoordinator.derive_intelligence()` | ✅ |
| 6 | FaceService consumer migration | `app/face_service.py` → coordinator seam | ✅ |
| 7 | Architecture tests | `test_sprint15_platform_core_hardening_green.py` | ✅ 7/7 |

---

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| `EngCapabilityRegistry` exposes 116 ENG-* IDs | ✅ |
| `register_intelligence_capabilities()` binds ENG-0100…0114 | ✅ |
| `IntelligenceCoordinator.derive()` validates bundle contract | ✅ |
| `PlatformCoreCoordinator.derive_intelligence()` delegates to ENG-0100 | ✅ |
| `FaceService` no longer calls `derive_intelligence` directly | ✅ |
| Contract Plane lists `IntelligenceBundle` descriptor | ✅ |
| Sprint 1 regression tests still pass | ✅ |

---

## Partials Strengthened (Still 🟡 — Full ✅ at Sprint 8)

| ENG ID | Sprint 1.5 Change | Remaining for ✅ |
|--------|-------------------|----------------|
| ENG-0000 | Intelligence seam + coordinator property | All consumers migrate (Sprint 8) |
| ENG-0007 | IntelligenceBundle public contract | Full Part 02 contract coverage |
| ENG-0008 | Full catalog + intelligence registration | Pipeline uses formal registry (Sprint 8) |
| ENG-0100 | Coordinator facade live | Domain engines deepen in Sprint 2 |

---

## New / Updated Repository Modules

```
src/venruk/intelligence/coordinator.py          # ENG-0100 (new)
src/venruk/contracts/intelligence_bundle.py   # ENG-0007 (new)
src/venruk/platform/eng_capability_catalog.py   # 116 entries
src/venruk/platform/eng_capability_registry.py  # intelligence registration
src/venruk/app/core_coordinator.py              # derive_intelligence seam
src/venruk/app/face_service.py                  # coordinator consumer
src/venruk/contracts/platform_core.py           # IntelligenceBundle descriptor
tests/unit/platform/test_sprint15_platform_core_hardening_green.py
```

---

## Layer Coverage Impact

| Layer | Before | After |
|-------|--------|-------|
| Part 02 Platform Core | 85% | **88%** (strengthened partials) |
| Part 03 Platform Intelligence | 47% | **47%** (ENG-0100 coordinator module) |

---

## Test Gate

```bash
uv run pytest tests/unit/platform/test_sprint1_platform_core_green.py \
  tests/unit/platform/test_sprint15_platform_core_hardening_green.py -q
```

---

**Sprint 1.5 complete.** Ready for Sprint 2 — Platform Intelligence Completion.

**Gap tracker:** `livetracker/PART_02_PLATFORM_CORE_GAP_TRACKER.md`
