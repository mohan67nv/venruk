# MRP-11 evidence — Wave C (W21–22)

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| P5-S2 fleet 100 | `PQP-5/evidence/fleet-100-live.json`, `test_fleet_100_live_mrp11.py` | ✅ |
| IF IS8 rate limits | `api/middleware.py`, `rate_limit.py` API routes, test | ✅ |
| IF IS9 CronJob | `deploy/k8s/backup-cronjob.yaml`, cronjob test | ✅ |
| ES10 SaaS+LLM | `SAAS_DEPLOYMENT_GUIDE.md`, `LLM_GOVERNANCE.md`, `air-gapped.md` | ✅ |
| ES11 trust/pricing | `TRUST_CENTER.md`, `PRICING.md` | ✅ |
| IR S8 IDE/MCP | `IDE_MCP_GOLDEN_PATH.md`, `jetbrains/mcp_bridge.py` | ✅ beta |
| P8-S2 pricing page | `docs/enterprise/PRICING.md` | ✅ preview |

## Tests

```bash
pytest tests/unit/fleet/test_fleet_100_live_mrp11.py \
  tests/unit/api/test_api_rate_limit_mrp11.py \
  tests/unit/platform/test_backup_cronjob_mrp11.py \
  tests/unit/integrations/test_ide_mcp_mrp11.py -v
```

## Notes

- Fleet 100 test uses mocked `ScanService` for gate-friendly SLA; live clone run documented in PQP-5 plan.
- Full JWKS OIDC and pen test scope deferred to MRP-12.
