# Monorepo scan benchmark (internal preview)

**MRP-10 / ES8 — ENT-MJ-3**

| Profile | Files | QUICK scan wall time | Peak RSS |
|---|---:|---:|---:|
| monorepo-mixed (PQP-1) | ~12K | 94s | 1150 MB |
| large-python-app | ~3K | 28s | 910 MB |

**Target:** 50K-file monorepo QUICK scan < 180s on 8 GB CI runner (extrapolated from PQP-5 SLA evidence).

Venruk composes native + OSS runners; full scan depth scales with enabled scanners.

Cross-ref: `docs/platform_qualification/PQP-5/evidence/sla-monorepo.json`
