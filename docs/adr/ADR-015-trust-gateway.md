# ADR-015 — Trust gateway for Org+ surfaces

**Status:** ACCEPTED  
**Date:** 2026-07-01  
**MRP Sprint:** MRP-08 / AR AS10

## Context

Dashboard, MCP, and REST API expose Org+ data. Solo mode trusted header-based identity; production staging must enforce JWT + RBAC.

## Decision

1. **`IdentityContext`** resolved at the trust boundary (`dashboard/server.py`, `api/server.py`).
2. **`VENRUK_AUTH_MODE=production`** requires Bearer JWT on protected routes.
3. **`require_scope()`** gates write/admin operations (RBAC via `venruk.trust.scopes`).
4. Health probes (`/health/live`, `/health/ready`, `/metrics`) remain unauthenticated.

## Enforcement points

| Surface | Dependency | Gate |
|---|---|---|
| Dashboard `/api/*` | `require_auth` / `require_scope` | GATE-B1 |
| Dashboard notify/realtime | `_require_any_auth` | GATE-B1 |
| Enterprise REST API | JWT middleware | production |

## Consequences

- Staging compose/K8s set `VENRUK_AUTH_MODE=production` + `VENRUK_JWT_SECRET`.
- Surface modularization (route packages) continues in Wave C without changing trust rules.
- Closes **AR-V1-8**, **AR-L-5** (trust boundary documented).

Cross-ref: [ADR-012 WorkspaceService seam](./ADR-012-workspace-service-seam.md)
