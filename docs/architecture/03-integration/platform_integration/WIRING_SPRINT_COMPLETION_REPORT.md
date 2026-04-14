# Gen1–Gen3 Wiring Sprint — Completion Report

**Date:** 2026-06-27  
**Protocol:** Platform Integration Implementation Protocol v2.0

## Sprint completion matrix

| Sprint plan item | Implemented | Evidence |
|---|---|---|
| W-E1 ScanService persist | YES | `scan_service.py`, `runtime_orchestrator.py` |
| W-E2 Dashboard store-only | YES | `dashboard/server.py`, `page.tsx` |
| W-E2 Fleet view | YES | `/api/fleet`, `FleetHealth.tsx` |
| W-E3 Fabric auto-inject | YES | `copilot.py`, `resolve_fabric()` |
| W-E4 Outcomes webhooks | YES | `integrations/outcomes.py` |
| W-E4 Recommendations | YES | `learning propose-recommendations` |
| W-E5 Cron template | YES | `.github/workflows/venruk-learning-snapshot.yml` |
| W-E5 SaaS hook | YES | `saas/control_plane.py` |
| W-E6 Store RBAC | YES | `store/_filesystem.py`, `_postgres.py` |

**Missing items:** None

## Files touched (composition layer)

- `src/venruk/app/scan_service.py`
- `src/venruk/app/runtime_orchestrator.py`
- `src/venruk/cli/commands/scan.py`, `ci.py`, `copilot.py`, `learning.py`
- `src/venruk/dashboard/server.py`, `web/src/**`
- `src/venruk/integrations/outcomes.py`, `jira.py`
- `src/venruk/autonomous/engine.py`
- `src/venruk/store/_filesystem.py`, `_postgres.py`, `exceptions.py`
- `src/venruk/api/server.py`
- `src/venruk/core/config.py`
- `src/venruk/saas/control_plane.py`

## Tests added

- `tests/integration/test_scan_store_wiring.py`
- `tests/unit/store/test_rbac_read.py`
- `tests/unit/integrations/test_outcomes.py`
