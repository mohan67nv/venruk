# ADR-013: Job Orchestration Seam (Phase 6)

**Status:** Proposed  
**Date:** 2026-06-27  
**Context:** MRP-03 / P10-S2 / DR-P6-002

## Decision

1. Fleet scans and long-running intelligence runs use a **JobQueue** abstraction.
2. `WorkspaceService` remains synchronous for single-repo; jobs wrap multi-repo/fleet.
3. Job contract: `{ job_id, status, created_at, result_workspace_id? }`.
4. Implementation stub in MRP-03; worker in MRP-10+.

## References

- [ADR-012 WorkspaceService](./ADR-012-workspace-service-seam.md)
- [PQP10_REMEDIATION_SPRINT_PLAN.md](../platform_qualification/PQP-10/PQP10_REMEDIATION_SPRINT_PLAN.md)
