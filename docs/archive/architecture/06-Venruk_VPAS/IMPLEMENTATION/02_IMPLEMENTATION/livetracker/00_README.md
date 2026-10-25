# Live Trackers — VPAS Implementation Program

**Purpose:** Per-layer gap trackers updated after every sprint through MVP (Sprint 8 recheck).

---

## Who updates this (you do not edit manually)

**Cursor / implementation agent** updates livetracker files at the **end of each sprint** when you say e.g. “start Sprint N” or “finish Sprint N.”

You only need to:

1. Run sprints per `11_MASTER_VPAS_SPRINT_PLAN.md`
2. Review the tracker rollup when you want status
3. At Sprint 8 MVP, sign off the recheck checklists (or approve deferrals)

The agent will: edit `livetracker/PART_XX_*.md` → sync matrix / mapping / codebase status → add link in `03_SPRINTS/SPRINT_N_*.md` → commit when you ask.

---

| Tracker | Layer | ENG IDs | Last verified |
|---------|-------|---------|---------------|
| [PART_02_PLATFORM_CORE_GAP_TRACKER.md](./PART_02_PLATFORM_CORE_GAP_TRACKER.md) | Part 02 Platform Core | ENG-0000…0011 (12) | Sprint 2 |
| [PART_03_INTELLIGENCE_GAP_TRACKER.md](./PART_03_INTELLIGENCE_GAP_TRACKER.md) | Part 03 Platform Intelligence | ENG-0100…0114 (15) | Sprint 2 |

| [PART_04_REASONING_GAP_TRACKER.md](./PART_04_REASONING_GAP_TRACKER.md) | Part 04 Engineering Reasoning | ENG-0200…0213 (13) | Sprint 3 |
| [PART_05_EXPERIENCE_GAP_TRACKER.md](./PART_05_EXPERIENCE_GAP_TRACKER.md) | Part 05 Engineering Experience | ENG-0300…0310 (11) | Sprint 4 |
| [PART_06_PRESENTATION_GAP_TRACKER.md](./PART_06_PRESENTATION_GAP_TRACKER.md) | Part 06 Presentation Platform | ENG-0400…0414 (Sprint 5 scope) | Sprint 5 |
| [PART_07_ENGINEERING_OS_GAP_TRACKER.md](./PART_07_ENGINEERING_OS_GAP_TRACKER.md) | Part 07 Engineering OS | ENG-0700…0714 (Sprint 6 scope) | Sprint 6 |
| [PART_08_ENTERPRISE_GAP_TRACKER.md](./PART_08_ENTERPRISE_GAP_TRACKER.md) | Part 08 Enterprise Platform | ENG-0800…0815 (Sprint 7 scope) | Sprint 7 |
| [MVP_FREEZE_RECHECK.md](./MVP_FREEZE_RECHECK.md) | All layers P0/P1 sign-off | Sprint 8 recheck | Sprint 8 |

**Planned (add as sprints complete):**

---

## Update rule (every sprint — agent workflow)

| Step | Action | Owner |
|------|--------|-------|
| 1 | Update `livetracker/PART_XX_*_GAP_TRACKER.md` (status, sprint delta, gap to ✅, rollup %) | **Agent** |
| 2 | Sync `01_IMPLEMENTATION_MATRIX.md` layer rollup | **Agent** |
| 3 | Sync `04_MODULE_MAPPING.md` for affected ENG IDs | **Agent** |
| 4 | Sync `05_CODEBASE_STATUS.md` §Part XX | **Agent** |
| 5 | Add tracker link in `03_SPRINTS/SPRINT_N_*.md` | **Agent** |
| 6 | Create new tracker file when a layer sprint completes (e.g. Part 04 after Sprint 3) | **Agent** |
| 7 | Git commit + push when user requests | **Agent** (on ask) |

**You do not need to edit tracker files yourself** unless you want to override agent entries.

---

## Scoring (all trackers)

| Status | Weight |
|--------|--------|
| ✅ Implemented | 100% |
| 🟡 Partial | 50% |
| ⬜ Missing | 0% |

```
Layer % = (✅ × 1.0 + 🟡 × 0.5 + ⬜ × 0.0) / registry count × 100
```

Matrix **milestone labels** (e.g. 88%, ~70%) are sprint targets — not substitutes for the formula above.

---

## MVP recheck

Sprint 8 — Venruk MVP Freeze: each tracker’s checklist section must be signed off or deferrals documented with ADR.
