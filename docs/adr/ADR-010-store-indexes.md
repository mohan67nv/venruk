# ADR-010 — Store index architecture

**Status:** ACCEPTED  
**Date:** 2026-07-01  
**MRP Sprint:** MRP-07 / AR AS8

## Context

Search, fleet rollups, and dashboard list endpoints currently rebuild full workspaces or scan entire manifest trees. At scale this becomes O(n) per request.

## Decision

Introduce index ABCs in `store/indexes.py`:

- `FindingIndex` — query findings by scan or text needle
- `ScanSnapshotIndex` — list recent scans without loading payloads
- `DeploymentIndex`, `WorkspaceIndex` — Phase 6 stubs
- `TenantStoreRouter` — tenant-scoped path resolution

Filesystem implementations live in `store/_filesystem_indexes.py`. Postgres stubs in `store/_postgres_indexes.py`.

## Consequences

- Search can migrate to `FindingIndex.search()` without workspace rebuild (AR-L-2).
- Gen2 fleet registry durable contract documented separately (AR-G2-1 follow-up).
- No sharding yet — indexes project existing manifests only.

## Finding

Closes **AR-V1-5**, **AR-P6-G4** (index gate baseline).
