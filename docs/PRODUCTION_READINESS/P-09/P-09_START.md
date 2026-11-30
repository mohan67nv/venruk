# P-09 — Launch Readiness — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-22  
**Master plan:** [§ P-09](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-09--launch-readiness)  
**P-08 exit:** [P-08/SPRINT_EXIT.md](../P-08/SPRINT_EXIT.md)

---

## Sprint goal

Prepare **public launch** — Day-One journey verification, documentation, VDS theme fidelity (Editor Gray + Executive Hybrid), responsive spec, PR/PV exit gates.

**North-star:** A stranger can install, connect a repo, and reach first value without founder help.

**Exit targets:** Launch **65% → 85%** · Overall **94% → 97%**

---

## Wave tracker

| Wave | Focus | Status |
|------|-------|--------|
| 0 | Kickoff + live status | ✅ [WAVE0_EXIT.md](./WAVE0_EXIT.md) |
| 1 | Day-One journey manifest + BFF | ✅ [WAVE1_EXIT.md](./WAVE1_EXIT.md) |
| 2 | Launch docs index + link manifest | ✅ [WAVE2_EXIT.md](./WAVE2_EXIT.md) |
| 3 | Editor Gray + Executive Hybrid themes (G-21) | ✅ [WAVE3_EXIT.md](./WAVE3_EXIT.md) |
| 4 | Responsive spec M039 + launch readiness BFF | ✅ [WAVE4_EXIT.md](./WAVE4_EXIT.md) |
| 5 | GA checklist + PR/PV exit gates (G-23, PV-04) | ✅ [WAVE5_EXIT.md](./WAVE5_EXIT.md) |
| 6 | Sprint exit | ◻ [WAVE6_START.md](./WAVE6_START.md) |

---

## Key paths

| Area | Path |
|------|------|
| Day-One journey | `src/venruk/product/launch/day_one_journey.py` |
| Launch docs | `src/venruk/product/launch/docs_index.py` |
| Exit gates | `src/venruk/product/launch/exit_gates.py` |
| Launch BFF | `src/venruk/dashboard/routes/launch_routes.py` |
| VDS themes | `src/venruk/dashboard/web/src/vds/themes/` |

---

## Verification

```bash
uv run pytest tests/unit/product/test_*_p09_*_green.py \
  tests/unit/dashboard/test_*_p09_*_green.py -q
make lint-gate format-check-gate
make pre-pr
```

---

END
