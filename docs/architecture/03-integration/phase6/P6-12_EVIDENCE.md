# P6-12 evidence — FedRAMP path + enterprise ops (W51–52)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E4, P6-E9

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| FedRAMP path document (no cert claim) | `FEDRAMP_PATH.md` | ✅ |
| 24/7 support tier runbook | `SUPPORT_24X7_RUNBOOK.md` | ✅ |
| F500 reference case study templates | `REFERENCE_CASE_STUDY_TEMPLATE.md` | ✅ |
| On-prem parity verification | `onprem_parity.py` | ✅ |
| pgvector memory production deployment | `pgvector_memory.py`, `memory_factory.py` | ✅ |
| Fleet learning privacy audit | `fleet_privacy.py`, privacy audit doc | ✅ |

## Tests

```bash
pytest tests/unit/compliance/test_fedramp_path_p6_12.py \
  tests/unit/compliance/test_support_runbook_p6_12.py \
  tests/unit/enterprise/test_reference_case_study_p6_12.py \
  tests/unit/platform/test_onprem_parity_p6_12.py \
  tests/unit/intelligence/test_pgvector_memory_p6_12.py \
  tests/unit/learning/test_fleet_privacy_p6_12.py -v
```

## Exit criteria (P6-E9)

- Memory recall working on Postgres-backed store (sqlite CI stand-in; pgvector extension probed on real Postgres)
- Fleet learning privacy auditor green with cohort size gate
- Privacy officer review scheduled in `FLEET_LEARNING_PRIVACY_AUDIT.md`

## Next: P6-13

Integration hardening — connector soak, marketplace revocation, full-stack characterization.
