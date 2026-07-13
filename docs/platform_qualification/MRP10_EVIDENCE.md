# MRP-10 evidence — Wave C (W19–20)

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| P5-S1 API latency | `PQP-5/evidence/latency/API_LATENCY_MRP10.json`, `test_api_latency_mrp10.py` | ✅ |
| P10-S2 job contract | `job_contracts.py`, `POST /jobs/fleet-scan`, ADR-013 | ✅ |
| P4-S0 DR exercise | `PQP-4/evidence/DR_EXERCISE_MRP10.md`, restore script checks | ✅ |
| IF IS10 SaaS start | `saas/persistence.py`, `oidc.py`, `tenant_router.py`, migration 0003 | ✅ |
| ES8 benchmarks | `docs/enterprise/benchmarks/*` | ✅ |
| ES9 JetBrains | `integrations/jetbrains/`, capability inventory **active** | ✅ beta |
| ENT ES6 supply chain | `advisory_enricher.py`, `vs-snyk-deps.md`, Trivy doc | ✅ |

## Tests

```bash
pytest tests/unit/app/test_job_orchestrator_mrp10.py \
  tests/unit/platform/test_api_latency_mrp10.py \
  tests/unit/platform/test_dr_exercise_mrp10.py \
  tests/unit/saas/test_saas_persistence_mrp10.py \
  tests/unit/integrations/test_jetbrains_mrp10.py \
  tests/unit/sbom/test_advisory_enricher_mrp10.py -v
```

## Notes

- SaaS persistence: set `VENRUK_SAAS_PERSIST_PATH` for file-backed tenants; Postgres via Alembic `0003`.
- Enterprise store routing: set `VENRUK_ENTERPRISE_PROFILE=1` + `X-Venruk-Tenant` header.
- Full JWKS signature verification deferred to MRP-12 / P4-S1.
