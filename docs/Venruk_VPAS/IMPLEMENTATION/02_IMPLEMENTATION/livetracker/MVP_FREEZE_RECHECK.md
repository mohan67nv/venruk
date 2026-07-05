# MVP Freeze Recheck — All Layers (Sprint 8)

**Date:** 2026-07-05  
**Sprint:** 8 — Venruk MVP Freeze  
**Canonical plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`

---

## Rollup (post Sprint 8)

| Part | Tracker | Sprint gate | MVP recheck |
|------|---------|-------------|-------------|
| 02 Platform Core | `PART_02_PLATFORM_CORE_GAP_TRACKER.md` | Sprint 1–2 | ✅ P0/P1 closed |
| 03 Intelligence | `PART_03_INTELLIGENCE_GAP_TRACKER.md` | Sprint 2 | ✅ P0/P1 closed |
| 04 Reasoning | `PART_04_REASONING_GAP_TRACKER.md` | Sprint 3 | ✅ P0/P1 closed |
| 05 Experience | `PART_05_EXPERIENCE_GAP_TRACKER.md` | Sprint 4 | ✅ P0/P1 closed |
| 06 Presentation | `PART_06_PRESENTATION_GAP_TRACKER.md` | Sprint 5 | ✅ P0/P1 closed |
| 07 Engineering OS | `PART_07_ENGINEERING_OS_GAP_TRACKER.md` | Sprint 6 | ✅ P0/P1 closed |
| 08 Enterprise | `PART_08_ENTERPRISE_GAP_TRACKER.md` | Sprint 7 | ✅ P0/P1 closed |

---

## P0 Gap Sign-off

| Gap | Closed sprint | Evidence |
|-----|---------------|----------|
| G-P0-01 Capability Registry runtime | Sprint 1 | `eng_capability_registry.py` |
| G-P0-02 Contract Plane | Sprint 1 | `contracts/platform_core.py` |
| G-P0-03 Event spine | Sprint 1 + 6 | `event_spine.py`, OSEventRouter |
| G-P0-04 Reasoning consolidation | Sprint 3 | `reasoning/` package |
| G-P0-05 Reasoning Coordinator | Sprint 3 | `reasoning/coordinator.py` |
| G-P0-06 2031 frontend wire | Sprint 5 | v1 view routes + React |
| G-P0-07 SSE consumer | Sprint 5 | `useWorkspaceSse` |
| G-P0-08 Registry defect | Sprint 0 | doc fix |

**P0 open:** 0

---

## P1 Gap Sign-off

| Gap | Closed sprint | Evidence |
|-----|---------------|----------|
| G-P1-01 Platform Core Coordinator | Sprint 1 | `core_coordinator.py` |
| G-P1-02 Experience Coordinator | Sprint 4 | `experience/coordinator.py` |
| G-P1-03 Presentation Coordinator | Sprint 5 | `presentation/coordinator.py` |
| G-P1-04 Engineering OS Coordinator | Sprint 6 | `engineering_os/coordinator.py` |
| G-P1-05 Enterprise Coordinator | Sprint 7 | `enterprise/coordinator.py` |
| G-P1-06 Capability Runtime | Sprint 6 | `capability_runtime.py` |
| G-P1-07 Command Bus | Sprint 6 | `command_bus.py` |
| G-P1-08 Licensing Platform | Sprint 7 | `licensing.py` |
| G-P1-09 Portfolio Management | Sprint 7 | `portfolio.py` |
| G-P1-10 Scenario Engine | Sprint 3 | `reasoning/scenario_engine.py` |
| G-P1-11 Capability Intelligence | Sprint 2 | intelligence coordinator |
| G-P1-12 Decision actions → backend | Sprint 4+5 | v1 decision API |

**P1 open:** 0

---

## Pre-Sprint 9 alignment pass (per-layer sign-off)

Every in-scope ENG-* capability now resolves to a real, importable module with an
MVP coverage test. Deferrals are documented in **ADR-025**.

| Part | Sign-off | Coverage test |
|------|----------|---------------|
| 01 Foundation | `part-01/02-...-2026-07-05` | `test_part01_part02_hardening_green.py` |
| 02 Platform Core | `part-02-platform-core-mvp-2026-07-05` | `test_part01_part02_hardening_green.py` |
| 03 Intelligence | `part-03-intelligence-mvp-2026-07-05` | `test_part03_intelligence_mvp_green.py` |
| 04 Reasoning | `part-04-reasoning-mvp-2026-07-05` | `test_part04_reasoning_mvp_green.py` |
| 05 Experience | `part-05-experience-mvp-2026-07-05` | `test_part05_experience_mvp_green.py` |
| 06 Presentation | `part-06-presentation-mvp-2026-07-05` | `test_part06_presentation_mvp_green.py` |
| 07 Engineering OS | `part-07-engineering-os-mvp-2026-07-05` | `test_part07_os_mvp_green.py` |
| 08 Enterprise | `part-08-enterprise-mvp-2026-07-05` | `test_part08_enterprise_mvp_green.py` |

### Architectural flaws fixed in this pass

1. `derive_repository_intelligence` rejected coordinator kwargs → `TypeError` on `derive_domain("ENG-0101")`. **Fixed.**
2. Reasoning imported `ComparativeDecision` from the deprecated intelligence package → canonical models moved to `venruk.reasoning.decision_models`. **Fixed (V-02).**
3. Event spine → OS router feedback loop (dependency cycle). **Reverted; correct layering: OS router wraps spine.**
4. Experience coordinator reached into private `_experience` → public `compose_personalized`. **Fixed.**
5. Foundation coordinator called `SLAMonitor.platform_health()` statically → `get_sla_monitor()`. **Fixed.**

## Deferred (not MVP blockers) — see ADR-025

| Category | Count | Next sprint |
|----------|-------|-------------|
| Gen5 depth (memory pgvector, CI telemetry) | 3 | Post-MVP hardening |
| P3 Gen6+ | 14 | Sprint 10+ |
| P4 Future Evolution | 8 | Part 09 program |

---

## Certification artifacts

- `evidence/MVP_FREEZE_CERTIFICATION.md`
- `04_RELEASES/MVP_RELEASE_CRITERIA.md`
- `tests/architecture/test_sprint8_mvp_freeze_green.py`

**Next planned work:** Sprint 9 — Product Capabilities (PC-01…PC-05).
