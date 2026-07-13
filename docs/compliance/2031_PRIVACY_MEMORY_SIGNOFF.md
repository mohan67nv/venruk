# 2031 privacy + memory sign-off (P6-14 / P6-E9)

**Date:** 2026-07-01  
**Status:** Engineering review complete — privacy officer sign-off scheduled  
**Spec:** [FINAL_VENRUK_2031.md](../architecture/05-face(B)/FINAL_VENRUK_2031.md)

## Production GA criteria (P6-E9)

| Criterion | Engineering status | Evidence |
|---|---|---|
| pgvector memory on production Postgres | ✅ Factory + pgvector store (P6-12) | `pgvector_memory.py`, `memory_factory.py` |
| Fleet learning not de-anonymisable | ✅ Privacy auditor (P6-12) | `fleet_privacy.py` |
| Conversation answers cite snapshot fields | ✅ Grounding contract (Y36) | `intelligence/conversation/` |
| Explainability evidence gate | ✅ Y35 reasoning layer | `reasoning/explainability.py` |
| Privacy officer sign-off | 🔜 Scheduled Q3 2026 | This document |

## Memory anonymisation review

- Forbidden keys blocked in fleet exports (`tenant_id`, `repo_name`, `email`, `actor`, …)
- Minimum cohort size gate (`MIN_COHORT_SIZE = 10`)
- Tenant hashing via SHA-256 prefix (`tenant_hash` only in exports)
- Per-tenant memory isolation in `engineering_memory` table

## Conversation grounding review

Non-negotiable contract enforced in `EngineeringAssistant`:

1. Every factual claim cites ≥1 `evidence_ref` from the projection snapshot
2. Unanswerable questions return: _"I don't have that in the current scan."_
3. No answers from model training data — snapshot only
4. `ExplainabilityEngine.passes_evidence_gate()` requires ≥1 evidence ref

## Explainability governance (Part 6 Reasoning Layer)

- All AI conclusions expose why, evidence, confidence, sources, alternatives
- Conclusions without snapshot evidence → `grounded=False`, `confidence=low`
- Autonomous remediation always requires human review (all tiers)

## Verification

```python
from venruk.platform.governance_packs import verify_2031_privacy_memory_signoff
verify_2031_privacy_memory_signoff()
```

Evidence JSON: `docs/architecture/03-integration/phase6/evidence/p6-14-2031-privacy-memory-signoff.json`

## Privacy officer action

Schedule review of fleet learning DPA addendum and memory retention policy before P6-18 procurement sign-off.

## References

- [FLEET_LEARNING_PRIVACY_AUDIT.md](./FLEET_LEARNING_PRIVACY_AUDIT.md)
- [P6-12 evidence](../architecture/03-integration/phase6/P6-12_EVIDENCE.md)
