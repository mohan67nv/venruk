# MRP-14 evidence — Wave D (W27–28)

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| ES11 SOC 2 progress | `SOC2_OBSERVATION_PROGRESS.md`, `soc2-observation-mrp14.json` | ✅ |
| AR AS12 clearance | `PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md`, `DEPLOYABLE_CELLS.md` | ✅ |
| PQP 1–5 re-run | `PQP1–5_CLEARANCE.md`, `requal-mrp14.json` ×5 | ✅ |
| P7-S2 SSO security | `SSO_SECURITY_REVIEW.md`, `sso_security_checklist.py` | ✅ 8/8 |
| Case study polish | Updated `PILOT_CASE_STUDY.md` | ✅ |

## PQP 1–5 scores

| PQP | Score | Target | Status |
|---|---:|---:|---|
| PQP-1 | 96 | 95 | ✅ |
| PQP-2 | 86 | 85 | ✅ |
| PQP-3 | 91 | 90 | ✅ |
| PQP-4 | 93 | 92 | ✅ |
| PQP-5 | 93 | 92 | ✅ |

## Tests

```bash
pytest tests/unit/platform/test_pqp_clearance_mrp14.py \
  tests/unit/trust/test_sso_security_review_mrp14.py \
  tests/unit/platform/test_architecture_clearance_mrp14.py \
  tests/unit/platform/test_soc2_progress_mrp14.py -v
```

## Deferred to MRP-15

- PQP 6–10 re-qualification
- P8-S5 product re-qual
- P10-S5 architecture re-qual sign-off
- Full master scorecard ≥85 (GATE-D1)
