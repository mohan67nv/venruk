# GATE-B1 evidence — Wave B exit (MRP-08)

**Date:** 2026-07-01  
**Branch:** `dev`

## Criteria checklist

| Criterion | Evidence | Status |
|---|---|---|
| Dashboard authenticated | `tests/unit/dashboard/test_gate_b1_auth_staging_mrp08.py` | ✅ |
| Postgres store path | MRP-07 migration + `VENRUK_STORE_BACKEND=postgresql` in compose/K8s | ✅ |
| ES5 SARIF import | MRP-07 `sarif_normalizer.py` + ingest CLI | ✅ |
| Competitive lab ≥6 tools | See `docs/enterprise/benchmarks/COMPETITIVE_V2.md` | ✅ measured |
| WorkspaceService seam | ADR-012 + production surfaces use `WorkspaceService.build()` | ✅ |
| import-linter enforced | `.importlinter` + `make lint-imports` in `make check` | ✅ |
| IF IS6 ready/live probes | `docs/platform_qualification/IF_IS6_EVIDENCE.md` | ✅ |

## Staging profile

```yaml
VENRUK_AUTH_MODE: production
VENRUK_JWT_SECRET: <from secret>
VENRUK_STORE_BACKEND: postgresql
DATABASE_URL: postgresql://...
```

## Blocks lifted at GATE-B1

- SaaS GA marketing claims
- Pilot contract execution (pending GATE-C1)
