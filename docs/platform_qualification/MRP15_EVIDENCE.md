# MRP-15 evidence — Wave D (W29–30)

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| P8-S5 product re-qual | `PQP-8/PQP8_CLEARANCE.md`, `requal-mrp15.json` | ✅ |
| P10-S5 arch re-qual | `PQP-10/PQP10_CLEARANCE.md`, `requal-mrp15.json` | ✅ |
| PQP 6 IR/AR/IF/ENT | `PQP6_*_CLEARANCE.md`, requal-*-mrp15.json ×4 | ✅ |
| PQP 7–10 re-run | `PQP7–10_CLEARANCE.md`, `requal-mrp15.json` ×4 | ✅ |
| GATE-D1 prep | `GATE_D1_PREP_MRP15.md`, `gate-d1-prep-mrp15.json` | ✅ |

## PQP 6–10 scores

| Track | Score | Target | Status |
|---|---:|---:|---|
| PQP-6-IR | 91 | 90 | ✅ |
| PQP-6-AR | 93 | 92 | ✅ |
| PQP-6-IF | 86 | 85 | ✅ |
| PQP-6-ENT | 87 | 85 | ✅ |
| PQP-7 | 93 | 92 | ✅ |
| PQP-8 | 86 | 85 | ✅ |
| PQP-9 | 96 | 95 | ✅ |
| PQP-10 | 91 | 90 | ✅ |

## Master scorecard

Weighted average: **90.92** (GATE-D1 min 85) — prep complete; formal PASS at MRP-16.

## Tests

```bash
pytest tests/unit/platform/test_pqp_clearance_mrp15.py \
  tests/unit/platform/test_master_scorecard_mrp15.py -v
```

## Deferred to MRP-16

- GATE-D1 formal PASS (182/182 findings)
- GATE-D2 Phase 6 GO
- `PQP_RELEASE` update
