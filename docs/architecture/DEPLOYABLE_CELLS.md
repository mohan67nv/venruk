# Deployable cells architecture — AR-L-3 / MRP-14

**Status:** Accepted roadmap  
**Finding:** Monorepo wheel bundles CLI + dashboard without deployable cell separation

## Cell model

| Cell | Artifact | Runtime | Scale unit |
|---|---|---|---|
| **CLI** | `venruk` console | User laptop / CI | Per developer |
| **API** | `venruk.api.server` | Container / K8s | Horizontal pods |
| **Dashboard** | `venruk.dashboard.server` + static `frontend/` | Container / K8s | Horizontal pods |
| **Worker** | Job orchestrator (Phase 6) | Queue consumer | Fleet scan jobs |

## Current state (Wave D)

- Single Python package ships all cells (acceptable for Team+ POC)
- Optional extras: `[dashboard]`, `[observability]`, `[sbom]` per [PACKAGING.md](../engineering/PACKAGING.md)
- Postgres + filesystem store selectable via `VENRUK_STORE_BACKEND`

## Phase 6 target

1. Split worker process from API (queue adapter per ADR-007)
2. Dashboard static assets built from `web/` in CI only
3. Helm chart with independent replica counts per cell
4. Tenant routing at API + worker boundary

## Non-breaking rule

No cell split until GATE-D2. Document-only acceptance at MRP-14 satisfies AR-L-3 for AS12 clearance.
