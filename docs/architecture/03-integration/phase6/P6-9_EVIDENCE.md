# P6-9 evidence — Outcome benchmark dataset (W45–46)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E6, P6-E4

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Opt-in anonymized outcome aggregation | `saas/benchmark_service.py`, `benchmark_store.py` | ✅ |
| "Repos like yours improved X%" widget | `OutcomePeerBenchmarkWidget` + `/api/benchmark/outcomes` | ✅ |
| Engineering Benchmark production | `SaaSControlPlane.benchmark()` wired to cohort store | ✅ |
| ISO 27001 gap assessment | `docs/compliance/ISO27001_GAP_ASSESSMENT.md` | ✅ |
| ADR-022 | `docs/adr/ADR-022-outcome-benchmark-privacy.md` | ✅ |

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/benchmark/opt-in` | Read tenant opt-in state |
| POST | `/api/benchmark/opt-in` | Enable/disable opt-in |
| GET | `/api/benchmark/outcomes` | Peer cohort improvement headline |
| POST | `/api/benchmark/contribute` | Contribute anonymized before/after delta |

## Evidence bundle

- `phase6/evidence/p6-9-outcome-benchmark.json`
- `PQP-6/evidence/iso27001-gap-p6-9.json`

## Tests

```bash
pytest tests/unit/saas/test_outcome_benchmark_p6_9.py \
  tests/unit/dashboard/test_benchmark_api_p6_9.py \
  tests/unit/compliance/test_iso27001_gap_p6_9.py -v
```

## Next: P6-10

GTM trust engineering — SLA docs, incident response runbook, change management.
