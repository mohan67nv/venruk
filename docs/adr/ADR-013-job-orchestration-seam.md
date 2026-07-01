# ADR-013: Job Orchestration Seam (Phase 6)

**Status:** Accepted  
**Date:** 2026-06-27 (updated 2026-07-01 — MRP-10)  
**Context:** MRP-03 / P10-S2 / DR-P6-002

## Decision

1. Fleet scans and long-running intelligence runs use a **JobQueue** abstraction.
2. `WorkspaceService` remains synchronous for single-repo; jobs wrap multi-repo/fleet.
3. Job contract (`job_contracts.py`):
   - `JobRecord`: `{ job_id, job_type, status, created_at, project_root, result?, error? }`
   - `FleetScanJob`: `{ org_id, repo_roots, persist, scan_mode }`
   - `JobPollResult`: poll envelope with per-repo results
4. API routes: `POST /jobs/workspace`, `POST /jobs/fleet-scan` → 202 + `Location: /jobs/{id}`.
5. In-process `JobOrchestrator` implements the seam; external worker deferred to Phase 6 scale.

## MRP-10 implementation

| Component | Path |
|---|---|
| Contracts | `src/venruk/app/job_contracts.py` |
| Orchestrator | `src/venruk/app/job_orchestrator.py` |
| Fleet route | `POST /jobs/fleet-scan` in `api/server.py` |

## References

- [ADR-012 WorkspaceService](./ADR-012-workspace-service-seam.md)
- [PQP10_REMEDIATION_SPRINT_PLAN.md](../platform_qualification/PQP-10/PQP10_REMEDIATION_SPRINT_PLAN.md)
