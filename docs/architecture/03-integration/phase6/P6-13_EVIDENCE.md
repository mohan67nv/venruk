# P6-13 evidence — Integration hardening (W53–54)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E5, P6-E8, P6-E9

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Certified connector soak tests | `connector_soak.py`, soak JSON | ✅ |
| Marketplace revocation + rotation | `revocation.py`, ADR-023 | ✅ |
| Full-stack characterization suite | `test_characterization_suite_p6_13.py` | ✅ |
| `version6_procurement_complete/` diagrams | Mermaid + README | ✅ |
| 2031 procurement demo script | `PROCUREMENT_DEMO_2031.md` | ✅ |
| Persona matrix re-run | `test_2031_persona_matrix_staging_p6_13.py` | ✅ |

## Tests

```bash
pytest tests/unit/ecosystem/test_marketplace_revocation_p6_13.py \
  tests/unit/ecosystem/test_connector_certification_soak_p6_13.py \
  tests/performance/test_connector_soak_p6_13.py \
  tests/unit/platform/test_characterization_suite_p6_13.py \
  tests/integration/phase6/test_p6_13_scenarios.py \
  tests/architecture/test_2031_persona_matrix_staging_p6_13.py -v
```

## Exit criteria

Internal procurement demo scenarios verified for Business + Enterprise tiers; marketplace revocation drill green; full test suite ≥ 2400 tests.

## Next: P6-15

Observation buffer + scale tuning — SOC2 gap remediation, worker autoscaling, ModelRouter cost caps.
