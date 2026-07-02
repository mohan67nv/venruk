# ADR-022: Outcome benchmark privacy model (P6-9)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** Phase 4G.4 Engineering Benchmark production

## Decision

1. Cross-tenant outcome aggregation is **opt-in per tenant** (`.venruk/benchmark/opt_in.json`).
2. Contributions store **cohort key + metric + improvement_pct only** — no tenant IDs, repo names, or recommendation titles.
3. Peer statistics require **minimum cohort size of 10** before returning aggregates.
4. Dashboard exposes read/compare via `/api/benchmark/*`; writes require `ORG_ADMIN`.

## References

- [ADR-021 Custom Rule SDK](./ADR-021-custom-rule-sdk-marketplace-ga.md)
- P6-6 GDPR bulk erasure
