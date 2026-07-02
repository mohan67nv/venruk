# Version 9 — Platform Runtime Wiring

**Sprint:** 9  
**Date:** 2026-07-02  
**Status:** Current full-stack truth (Face S10 RC · Foundation FND6 · 2031 backend · NE-8)

## Files

| File | Purpose |
|------|---------|
| [top_level_static_adaptive_hook_workflow.mmd](./top_level_static_adaptive_hook_workflow.mmd) | **Top-level data workflow** — Static · Adaptive · Hook from one spine |
| [full_stack_architectural_workflow.mmd](./full_stack_architectural_workflow.mmd) | Detailed runtime wiring — dual servers, scanners, Gen2–4 platforms |

## Top-level model (Static · Adaptive · Hook)

All three paths share the **same data spine** — scan → IntelligenceStore → workspace → projection — then diverge:

| Path | Tier / trigger | Composition | How UI gets data |
|------|----------------|-------------|------------------|
| **Static** | Community–Team | `StaticModeComposition` — fixed widgets per mode | **Pull** — `GET /api/workspace/view/{kind}` |
| **Adaptive** | Business–Enterprise | `AdaptiveCompositionEngine` — intent + personalization | **Compose** — `POST /v1/api/workspace/compose` |
| **Hook** | All tiers (parallel) | No re-layout — **patches & invalidations** | **Push** — SSE, webhooks, watch, fleet materializer |

See [top_level_static_adaptive_hook_workflow.mmd](./top_level_static_adaptive_hook_workflow.mmd).

## What v9 adds over v8 / v7

| Topic | v8 | v7 | **v9** |
|-------|----|----|--------|
| Dual HTTP servers | Single dashboard | Partial | Dashboard BFF + Integration API |
| SSE endpoints | Generic | One stream | scan · workspace · patch streams |
| Event buses | Blended | Minimal | FaceEventBus · ScanEventBroadcaster · PatchEventBroadcaster |
| Storage | FS + memory | FS focus | IntelligenceStore SSOT + SnapshotStore + Dashboard DB sync + fleet materialized |
| Scanners | SAST focus | Fleet list | Native + infra + OSS compose + SARIF/CodeQL ingest |
| Fleet | — | Registry | Materializer on `scan.completed` |
| Jobs | — | — | JobOrchestrator async workspace/fleet jobs |
| Webhooks | — | — | Outbound HMAC + inbound runtime bridge |

## Render SVG

```bash
cd docs/images/version9_platform_runtime_wiring
PUPPETEER_EXECUTABLE_PATH="$(find $TMPDIR -name chrome-headless-shell -type f 2>/dev/null | head -1)" \
  mmdc -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json \
  -i full_stack_architectural_workflow.mmd \
  -o full_stack_architectural_workflow.svg
```

Or paste into [Mermaid Live Editor](https://mermaid.live).

## Code anchors

- Entry: `src/venruk/cli/app.py`, `dashboard/server.py`, `api/server.py`, `integrations/mcp_server.py`
- Pipeline: `app/scan_service.py`, `pipeline/pipeline.py`, `stages/*.py`
- Store: `store/_filesystem.py`, `store/_postgres.py`, `dashboard/store_sync.py`
- Face: `app/face_service.py`, `projections/builder.py`
- Events: `contracts/events.py`, `contracts/event_bus.py`, `platform/sse.py`, `platform/realtime_bridge.py`, `dashboard/realtime.py`
- BFF: `dashboard/v1_routes.py`, `dashboard/notify_routes.py`

## Related

- [version8_e2e_data_event_flow](../version8_e2e_data_event_flow/) — superseded styling reference
- [version7_2031_rc_architecture](../version7_2031_rc_architecture/) — 2031 route inventory reference
- [FACE_FOUNDATION_2031_CLOSEOUT.md](../../architecture/05-face(B)/FACE_FOUNDATION_2031_CLOSEOUT.md)
