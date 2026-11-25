# P-08 — Enterprise Operations + PR Velocity — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-22  
**Master plan:** [§ P-08](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-08--enterprise-operations)  
**P-07 exit:** [P-07/SPRINT_EXIT.md](../P-07/SPRINT_EXIT.md)

---

## Sprint goal

Enterprise buyer readiness — admin settings BFF, OIDC production hardening, INTEL B2 stubs, GitHub App + MCP tier gates.

---

## Wave tracker

| Wave | Focus | Status |
|------|-------|--------|
| 0 | Kickoff + live status | ✅ [WAVE0_EXIT.md](./WAVE0_EXIT.md) |
| 1 | OIDC production profile | ✅ [WAVE1_EXIT.md](./WAVE1_EXIT.md) |
| 2 | Settings admin BFF (M021, M030–M034, M037) | ✅ [WAVE2_EXIT.md](./WAVE2_EXIT.md) |
| 3 | INTEL B2-3 passport + B2-6 noise budget | ✅ [WAVE3_EXIT.md](./WAVE3_EXIT.md) |
| 4 | B2-9 MCP/App tier gates + PR-01 webhook | ✅ [WAVE4_EXIT.md](./WAVE4_EXIT.md) |
| 5 | Compliance posture + audit export + SOC2 | ◻ Planned |
| 6 | Sprint exit | ◻ Planned |

---

## Verification

```bash
uv run pytest tests/unit/**/*p08*wave*_green.py -q
make lint-gate format-check-gate
```

---

END
