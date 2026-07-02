# Phase 5, Phase 6 & Gen1–Gen3 Wiring — Plan Index

**Status:** Planning documents only (no implementation)  
**Created:** 2026-06-26  
**Purpose:** Single entry point for sprint breakdowns, dependencies, and diagrams.

---

## Plan documents

| Document | Scope | Duration |
|---|---|---|
| [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md) | Parity Layers 1–3: specialist depth, runtime bridge, IDE/GitHub App/dashboard | 26 weeks (13 sprints) |
| [PHASE6_SPRINT_PLAN.md](PHASE6_SPRINT_PLAN.md) | Parity Layers 4–6: scale, marketplace, GTM trust, procurement sign-off | 36 weeks (18 sprints) |
| [native_engine/NATIVE_ENGINE_SPRINT_PLAN.md](native_engine/NATIVE_ENGINE_SPRINT_PLAN.md) | **Native scan engine 2031:** Auth, API, AI-trust, infra, benchmark launch | 16 weeks (8 sprints) |
| [post_phase6/POST_PHASE6_MAINTENANCE_PLAN.md](post_phase6/POST_PHASE6_MAINTENANCE_PLAN.md) | Maintenance + GTM scale-out (MP6-1…MP6-4) | 8 weeks (4 sprints) |
| [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md) | Boundary wiring only — frozen Gen1/Gen2/Gen3 engines | 8 weeks (4 sprints) |

---

## Recommended execution order

```mermaid
flowchart LR
    G4[Gen4 RC certified]
    W[Gen1-3 wiring W-1 to W-4]
    P5[Phase 5 P5-1 to P5-13]
    P6[Phase 6 P6-1 to P6-18]
    MP6[MP6 maintenance]
    NE[Native Engine NE-1 to NE-8]

    G4 --> W
    G4 --> P5
    W --> P5
    P5 --> P6
    W --> P6
    P6 --> MP6
    MP6 --> NE
```

1. ✅ Gen4 RC certify + freeze (done)
2. **Gen1–Gen3 wiring marathon** — before P5-7 (dashboard fleet) and before P6-2 (scale)
3. **Phase 5** — blueprint first (P5-1), RC at P5-13
4. **Phase 6** — blueprint first (P6-1), procurement sign-off at P6-18 ✅
5. **MP6** — post-Phase-6 maintenance + GTM ✅
6. **Native Engine NE-1…NE-8** — launch native scan 8.5/10 ← **current**
7. **Must-pause track** — SOC2, pen test, F500 pilots in parallel ([Must_pause doc](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md))

---

## Score progression

| Phase | Plan target | Current est. | Plan doc |
|---:|---:|---:|---|
| 3 | 88 | ~85 (Gen4 frozen) | — |
| 4 | 90–92 | ~68% deliverables | — |
| 5 | 93–95 | ~8% | [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md) |
| 6 | 95–98 | ~3% | [PHASE6_SPRINT_PLAN.md](PHASE6_SPRINT_PLAN.md) |

---

## Standalone diagrams

Mermaid source files (render to SVG per [docs/images/README.md](../images/README.md)):

| File | Description |
|---|---|
| [planning_phase5_6/01-phase5-dependency-graph.mmd](../images/planning_phase5_6/01-phase5-dependency-graph.mmd) | Phase 5 epic dependencies |
| [planning_phase5_6/02-phase5-gantt.mmd](../images/planning_phase5_6/02-phase5-gantt.mmd) | Phase 5 timeline |
| [planning_phase5_6/03-phase6-dependency-graph.mmd](../images/planning_phase5_6/03-phase6-dependency-graph.mmd) | Phase 6 epic dependencies |
| [planning_phase5_6/04-phase6-gantt.mmd](../images/planning_phase5_6/04-phase6-gantt.mmd) | Phase 6 timeline |
| [planning_phase5_6/05-must-pause-vs-engineering.mmd](../images/planning_phase5_6/05-must-pause-vs-engineering.mmd) | External gates vs engineering |
| [planning_phase5_6/06-gen123-wiring-deps.mmd](../images/planning_phase5_6/06-gen123-wiring-deps.mmd) | Wiring epic dependencies |
| [planning_phase5_6/07-gen123-data-flow.mmd](../images/planning_phase5_6/07-gen123-data-flow.mmd) | Frozen data flow contract |
| [planning_phase5_6/08-wiring-vs-phase5-gantt.mmd](../images/planning_phase5_6/08-wiring-vs-phase5-gantt.mmd) | Wiring vs Phase 5 schedule |
| [planning_phase5_6/09-execution-order.mmd](../images/planning_phase5_6/09-execution-order.mmd) | Overall recommended order |

---

## Process commitment

Before any phase is marked complete or frozen:

1. **Reject-first audit** — compare frozen blueprint vs code, APIs, package layout, tests
2. **Omission list** — numbered, architectural only
3. **Implement all RC1 omissions**
4. **Re-audit until zero**
5. **RC certification report**
6. **Update** [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md) + `docs/images/versionN_*`

---

## Related documents

| Document | Role |
|---|---|
| [PLATFORM_ROADMAP.md](../00-platform/PLATFORM_ROADMAP.md) | Master roadmap |
| [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md) | Living completion tracker |
| [GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md) | Approved wiring points |
| [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md) | Non-code gates |
