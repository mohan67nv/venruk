# Fleet learning privacy audit (P6-12 / P6-E9)

**Date:** 2026-07-01  
**Status:** Engineering controls verified — **privacy officer review scheduled**  
**Spec:** [FINAL_VENRUK_2031.md](../architecture/05-face(B)/FINAL_VENRUK_2031.md) fleet learning anonymisation

## Scope

Opt-in fleet learning exports used for outcome benchmarks and pattern summaries. No raw tenant identifiers, repository names, or PII may leave the tenant boundary.

## Controls implemented

| Control | Implementation |
|---|---|
| Forbidden identifier keys | `FleetLearningPrivacyAuditor` rejects `tenant_id`, `repo_name`, `email`, `actor`, etc. |
| Tenant hashing | `hash_tenant()` → 16-char SHA-256 prefix (`tenant_hash` only) |
| Email detection | Regex scan on serialized payload |
| Minimum cohort size | `MIN_COHORT_SIZE = 10` — exports blocked below threshold |
| Memory store isolation | Per-tenant `engineering_memory` rows; pgvector backend (P6-12) |

## Code references

- `src/venruk/learning/fleet_privacy.py` — audit helpers
- `src/venruk/intelligence/pgvector_memory.py` — production memory backend
- `src/venruk/intelligence/memory_factory.py` — Postgres vs filesystem selection

## Privacy officer review (scheduled)

| Item | Owner | Target |
|---|---|---|
| DPA addendum for fleet learning | Legal | 2026-Q3 |
| Retention period for cohort aggregates | Privacy | 2026-Q3 |
| Customer opt-out UX copy | Product | P6-15 |

## Test evidence

```bash
pytest tests/unit/learning/test_fleet_privacy_p6_12.py -v
```

Evidence JSON: `docs/architecture/03-integration/phase6/evidence/p6-12-fleet-privacy-audit.json`

## References

- [P6-9 outcome benchmark](../architecture/03-integration/phase6/P6-9_EVIDENCE.md)
- [GDPR erasure scale (P6-6)](../architecture/03-integration/phase6/P6-6_EVIDENCE.md)
