# Service Boundaries — Venruk Phase 5–6

**Status:** DESIGN DOCUMENT  
**Date:** 2026-06-30  
**MRP Sprint:** MRP-05 / AR AS5  
**Epic:** MR-E21  

## Purpose

Define the service boundary contract for all surface-level APIs (dashboard, API
server, MCP, CLI). Every external surface **must** go through a named service
rather than calling internal modules directly.

## Service Inventory

| Service | Path | Responsibility | Consumers |
|---|---|---|---|
| `FaceService` | `src/venruk/app/face_service.py` | Build + render Face projections (views, reports, diffs) | Dashboard, API, CLI |
| `ScanService` | `src/venruk/app/scan_service.py` | Trigger scans, pipeline orchestration | CLI, CI gates |
| `WorkspaceService` | `src/venruk/app/workspace_service.py` | Build EngineeringWorkspace read model | Dashboard, copilot, IDE |
| `ReviewService` | (Phase 6 — new) | Review lifecycle (create, approve, reject) | API, MCP |
| `RuntimeCorrelationService` | (Phase 6 — new) | Ingest runtime events, correlate to findings | Webhook handlers |
| `DevToolsService` | (Phase 6 — new) | Explain/impact/reachability as a service | MCP, CLI, IDE |
| `CapabilityInventoryService` | (Phase 6 — new) | Register and query platform capabilities | Admin, tier gate |

## Rules

1. **No surface bypass.** Dashboard routes, API endpoints, MCP tools, and CLI
   commands MUST call a Service (via its public API) rather than importing
   internal pipeline/stage/strategy modules directly.

2. **Local implementations first.** For Phase 5, all Services compose existing
   modules (no new Gen changes). Phase 6 introduces optional remote/async
   implementations behind the same protocol.

3. **Local implementations live in `services/local/`.** Remote implementations
   in `services/remote/`. Shared protocols in `services/protocols/`.

4. **Each Service has a published dependency list.** The ADR index tracks which
   services depend on which backends (store, pipeline, intelligence).

## Dependency Map

```
Dashboard ──→ FaceService ──→ WorkspaceService ──→ ScanService ──→ Store
API ────────→ FaceService
CLI ────────→ ScanService
MCP ────────→ DevToolsService (Phase 6)
CI Gate ────→ ScanService
Webhook ────→ RuntimeCorrelationService (Phase 6)
```

## Findings Closed

- **AR-V1-2:** Service protocols defined, no ad hoc module imports from surfaces
- **AR-P6-G3:** Protocol documentation exists for Phase 6 migration