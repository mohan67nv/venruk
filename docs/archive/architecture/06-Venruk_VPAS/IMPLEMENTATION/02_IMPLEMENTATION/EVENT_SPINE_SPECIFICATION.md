# Event Spine Specification

**Date:** 2026-07-05  
**Sprint:** 1 — Platform Core Completion  
**ENG IDs:** ENG-0006 (Event Bus), ENG-0713 (OS Event Bus — Sprint 6)  
**Status:** Canonical boundary specification

---

## Purpose

Venruk operates three parallel event buses. This document defines boundaries,
routing rules, and OS handoff points so events are never silently dropped.

VPAS architecture is unchanged — buses remain separate; routing is coordinated.

---

## Canonical Buses

| Bus | Kind | Module | Scope | Consumers |
|-----|------|--------|-------|-----------|
| **FaceEventBus** | `face` | `venruk.contracts.event_bus` | Face/workspace domain events | Read model cache invalidation, audit log |
| **ScanSSE** | `scan_sse` | `venruk.platform.sse` | Scan lifecycle streaming | CLI watch, dashboard SSE, fleet hooks |
| **OutcomeBus** | `outcome` | `venruk.platform.event_bus` | Outcome ingestion | Fleet materializer, billing meter |

---

## Event Types by Bus

### FaceEventBus

| Event | Source | Action |
|-------|--------|--------|
| `ScanCompleted` | Scan pipeline | Invalidate derived caches |
| `SnapshotPersisted` | SnapshotStore | Invalidate read models |
| `IntelligenceDerived` | Intelligence bundle | Invalidate projections |
| `ProjectionBuilt` | ProjectionBuilder | Audit only |
| `ReportExported` | Export engine | Audit only |

**Router:** `EventSpineRouter.publish_face()` → `get_face_event_bus()`

### ScanSSE

| Stream | Endpoint | Action |
|--------|----------|--------|
| Scan progress | Pipeline stages | SSE to clients |
| Workspace patches | `platform/sse.py` | Live dashboard updates |

**Note:** ScanSSE does not publish to FaceEventBus directly — adapters MAY emit
both when a canonical snapshot is persisted.

### OutcomeBus

| Event | Source | Action |
|-------|--------|--------|
| Outcome ingestion | Jobs, fleet, learning | Materializer, analytics |

**Router:** `EventSpineRouter.publish_outcome()` → `get_outcome_event_bus()`

---

## Routing Rules

1. **Face events** SHALL only be published via `EventSpineRouter.publish_face()`.
2. **Outcome events** SHALL only be published via `EventSpineRouter.publish_outcome()`.
3. **SSE streams** SHALL not be merged into FaceEventBus (different transport).
4. **No silent drops** — every publish MUST reach at least one handler or log.
5. **Sprint 6** adds OS-level routing (ENG-0713) across all three buses.

---

## OS Handoff Points (Sprint 6)

| Handoff | From | To | Sprint |
|---------|------|-----|--------|
| Scan complete → outcome | Pipeline | OutcomeBus | Sprint 6 |
| Snapshot persist → face | SnapshotStore | FaceEventBus | ✅ exists |
| Fleet job → outcome | Job Engine | OutcomeBus | Partial |
| Watch → SSE | CLI | ScanSSE | ✅ exists |

---

## Implementation

| Component | Path | Sprint |
|-----------|------|--------|
| EventSpineRouter | `src/venruk/platform/event_spine.py` | Sprint 1 |
| FaceEventBus | `src/venruk/contracts/event_bus.py` | Implemented |
| OutcomeEventBus | `src/venruk/platform/event_bus.py` | Partial |
| ScanSSE | `src/venruk/platform/sse.py` | Partial |

---

## Validation

- `tests/unit/platform/test_sprint1_platform_core_green.py` — router boundary tests
- Sprint 6 acceptance: OS Event Bus routes across all three without loss

---

*Architecture frozen. Implementation adapts to VPAS.*
