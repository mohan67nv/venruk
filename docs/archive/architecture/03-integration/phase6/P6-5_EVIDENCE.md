# P6-5 evidence — Store sharding + 2000-repo proof (W37–38)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E1, P6-E2

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Org-level store sharding | `store/sharding.py`, ADR-019 | ✅ |
| Tenant router org delegation | `TenantStoreRouter.resolve(..., org_id=)` | ✅ |
| 2000-repo synthetic proof | `phase6/evidence/p6-5-fleet-2000-proof.json` | ✅ |
| Production billing integration | `platform/billing.py` (JSONL + Stripe adapter) | ✅ |
| Performance regression suite | `test_p6_5_scale_gates.py` | ✅ |
| Procurement scale proof | [P6-5_SCALE_PROOF.md](P6-5_SCALE_PROOF.md) | ✅ |

## SLA gates (CI)

| Gate | Budget | Test |
|---|---|---|
| Monorepo full scan | ≤ 300s | `test_monorepo_benchmark_p6_2.py` |
| Fleet 2000 nightly | ≤ 300s | `test_fleet_2000_p6_5.py` |
| Regression aggregator | all pass | `test_p6_5_scale_gates.py` |

## Tests

```bash
pytest tests/unit/store/test_store_sharding_p6_5.py \
  tests/unit/platform/test_billing_meter_p6_5.py \
  tests/performance/test_fleet_2000_p6_5.py \
  tests/performance/test_p6_5_scale_gates.py -v
```

## Next: P6-6

EU/US data residency, private cell deployment guide, GDPR erasure at scale.
