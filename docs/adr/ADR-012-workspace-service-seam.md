# ADR-012: WorkspaceService as Sole Composition Seam

**Status:** Accepted  
**Date:** 2026-06-27  
**Deciders:** Principal Architect  
**Context:** MRP Wave A — P10-G10-01, AR-RC1-1, DR-P6-001

---

## Context

Multiple surfaces (`dashboard/server.py`, MCP, devtools, search) call `create_workspace()` directly, bypassing `IntelligenceRuntimeOrchestrator`. This skips Gen1–Gen3 for Organization+ profiles and blocks Phase 6 job orchestration.

## Decision

1. Introduce **`WorkspaceService.build()`** as the only supported path to `EngineeringWorkspace` in production surfaces.
2. `create_workspace()` becomes internal/deprecated; orchestrator invokes WorkspaceService.
3. **DeploymentProfile** gates which orchestrator steps run (solo → enterprise).
4. Implementation lands MRP-02 (P10-S1); ADR frozen in MRP-01.
5. Phase 6 feature work **blocked** until WorkspaceService enforced and tested.

## Consequences

**Positive:** Single composition hub; audit trail; Phase 6 fleet jobs attach cleanly.

**Negative:** Requires coordinated refactor across dashboard, MCP, search, devtools (IR S2).

## References

- [ADR-002-intelligence-runtime-orchestrator.md](./ADR-002-intelligence-runtime-orchestrator.md)
- [PQP10_REMEDIATION_SPRINT_PLAN.md](../platform_qualification/PQP-10/PQP10_REMEDIATION_SPRINT_PLAN.md)
