# Platform Baseline Report — Gen1–Gen3 Wiring Sprint

**Date:** 2026-06-27  
**Protocol:** Platform Integration Implementation Protocol v2.0

## Boundary status (pre-sprint)

| Boundary | Pre | Post |
|---|---|---|
| Scan → Store | CLI-only persist | ScanService single path |
| Dashboard → Store | Partial + cache.json | Store-only via sync-store |
| Fleet → Dashboard | CLI only | `/api/fleet` + FleetHealth UI |
| Gen2 → Copilot | Optional manual inject | Auto-inject Team+ |
| Outcomes webhooks | Not started | `integrations/outcomes.py` |
| Gen3 cron | CLI only | GitHub Action + SaaS hook |
| Store read RBAC | API only | Store `bind_identity()` |

## Frozen packages verified unchanged

- `src/venruk/intelligence/` — no edits
- `src/venruk/fabric/` — no edits
- `src/venruk/learning/` — no edits (public API calls only)

## Runtime path (canonical)

```
ScanService.scan(persist=True)
  → IntelligenceStore.save_scan
  → IntelligenceContextProvider.load_latest
  → EngineeringIntelligencePlatform.analyze
  → EngineeringIntelligenceFabric.notify_scan_complete
  → LearningFabric.snapshot_now (optional)
```
