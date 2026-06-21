# ADR-016 — Multi-agent planning gate

**Status:** ACCEPTED  
**Date:** 2026-07-01  
**MRP Sprint:** MRP-08 / AR AS11

## Context

Gen4 multi-agent planning could bypass Copilot stability tiers and reuse `CopilotPlanner` without architectural review.

## Decision

Multi-agent orchestration **must not** reuse `CopilotPlanner` or copilot registries until:

1. ADR-006 Gen5 boundary accepted.
2. Copilot stability tiers documented on all registries.
3. Phase 6 architecture clearance (AS12) green.

## Consequences

- New agent planners require ADR amendment.
- Closes **AR-G4-1**.
