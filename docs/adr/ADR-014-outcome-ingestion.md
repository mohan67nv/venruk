# ADR-014 — Outcome ingestion architecture

**Status:** ACCEPTED  
**Date:** 2026-07-01  
**MRP Sprint:** MRP-08 / AR AS9

## Context

Specialist and governance bridges called `LearningFabric.record_outcome()` directly. DORA proxy exports and copilot adapters had no shared contract or event path.

## Decision

1. **`OutcomeEvent`** — canonical payload in `platform/outcome_contracts.py`.
2. **`LearningIngestionService`** — single facade in `learning/ingestion.py`.
3. **`OutcomeEventBus`** — in-process pub/sub in `platform/event_bus.py` (queue adapter Phase 6).
4. Bridges in `specialists/bridge.py` and `governance/bridge.py` route through the facade.

## Consequences

- New outcome sources must emit `OutcomeEvent` via `LearningIngestionService`.
- DORA proxy schema remains `dora.proxy.v1`; canonical analytics via Gen3 later.
- Closes **AR-V1.1-4**, **AR-V1.1-9**, **AR-PI-1**.
