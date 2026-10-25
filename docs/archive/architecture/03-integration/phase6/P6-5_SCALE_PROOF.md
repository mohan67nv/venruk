# P6-5 scale proof — procurement attachment

**Sprint:** P6-5 (Weeks 9–10)  
**Audience:** Principal Architect sign-off, procurement RFP  
**Status:** PASS (synthetic gates)

## Summary

Venruk Phase 6 operational scale targets are met under synthetic qualification gates:

| Target | Requirement | Observed | Gate |
|---|---|---|---|
| Monorepo scan | Sub-5 min | See `p6-2-monorepo-benchmark.json` | ≤ 300s |
| Fleet nightly (2000 repos) | Sub-5 min | See `p6-5-fleet-2000-proof.json` | ≤ 300s |
| Store scale | Org partitions | 16-way sharding per tenant | ADR-019 |
| SaaS metering | Job-level billing | JSONL + Stripe adapter | `platform/billing.py` |

## Architecture

```text
Tenant cell
  └── shards/{0000..0015}/
        └── .venruk/store/   ← org-scoped partition (filesystem)
        └── postgres_partition_key = {tenant}_{partition}
```

## Evidence bundle

- `phase6/evidence/p6-2-monorepo-benchmark.json`
- `phase6/evidence/p6-5-fleet-2000-proof.json`
- `phase6/evidence/p6-5-scale-regression.json`

## CI enforcement

Performance regression gates run via `scripts/ci/test-gate-paths.txt` — merge blocked on SLA breach.

## Limitations

- 2000-repo proof uses mocked scan execution (same methodology as MRP-11/12 fleet gates).
- Stripe sync is adapter-ready; live Stripe API calls require `STRIPE_SECRET_KEY` in production.
