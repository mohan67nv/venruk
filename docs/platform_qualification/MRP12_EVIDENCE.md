# MRP-12 evidence — Wave C exit (W23–24) / GATE-C1

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| P5-S3 fleet 1000 | `PQP-5/evidence/fleet-1000-live.json`, `test_fleet_1000_live_mrp12.py` | ✅ |
| P4-S1 OIDC JWKS | `saas/oidc.py` JWKS verify, `OIDC_STAGING_GUIDE.md`, `test_oidc_jwks_mrp12.py` | ✅ |
| P7-S0 pen test scope | `docs/enterprise/PENTEST_SCOPE.md` | ✅ scheduled |
| IF IS12 security | `trust/encryption.py` KMS guard, plugin allowlist, SBOM retention, `IF_IS12_EVIDENCE.md` | ✅ |
| IR S9 tests | correlator negative, publish reset, scaffold smoke | ✅ |
| IR S10 packaging | `PACKAGING.md`, sbom/observability extras, `test_packaging_mrp12.py` | ✅ |
| P8-S3 pilot launch | `PILOT_LAUNCH.md` + LOI template | ✅ recruitment |
| GATE-C1 observability | `VENRUK_OTEL_ENABLED`, `configure_otel_from_env()` | ✅ |

## GATE-C1 checklist

| Criterion | Evidence |
|---|---|
| SaaS POC env live | IF IS10 persistence + OIDC staging guide |
| SSO on staging | JWKS verification path + control plane tests |
| Pen test booked | PENTEST_SCOPE.md with dated schedule |
| Pilot LOI | PILOT_LAUNCH.md template (execution in MRP-13) |
| Infra ≥75 | IS12 controls + observability stack entry |
| Observability stack | OTEL env hook (condition #4) |

## Tests

```bash
pytest tests/unit/fleet/test_fleet_1000_live_mrp12.py \
  tests/unit/saas/test_oidc_jwks_mrp12.py \
  tests/unit/platform/test_security_hardening_mrp12.py \
  tests/unit/platform/test_otel_configure_mrp12.py \
  tests/unit/platform/test_packaging_mrp12.py \
  tests/unit/platform/test_scaffold_smoke_mrp12.py \
  tests/unit/integrations/test_runtime_correlator_negative_mrp12.py \
  tests/unit/workflow/test_publish_registry_reset_mrp12.py -v
```

## Deferred to MRP-13

- P7-S1 pen test execution + remediation
- P8-S4 pilot metrics / case study
- P4-S2 SSO production enforce on Organization+ profile
- Full core-deps → `[dashboard]` migration
