# ADR-006 — Gen5 boundary (autonomous / SaaS experimental)

**Status:** ACCEPTED  
**Date:** 2026-07-01  
**MRP Sprint:** MRP-08 / AR AS11

## Context

`autonomous/` and `saas/` packages exist without Phase 6 qualification. Marketplace contracts are preparatory only.

## Decision

1. Packages marked `__experimental__ = True` until Phase 6 architecture clearance.
2. No production deployment profile may import autonomous engine or SaaS control plane.
3. Marketplace modules remain internal/preparatory until ADR-016 gate passes.

## Consequences

- CI and import-linter may quarantine experimental imports in Wave C.
- Closes **AR-V1.1-2**, **AR-G5-1**, **AR-V1.1-5** (partial).
