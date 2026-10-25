# P6-3 evidence — Parallel fleet analyze (W33–34)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E1

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Fleet analyze parallelism (50→500 repos) | `JobOrchestrator._run_fleet_batch()` | ✅ |
| Intelligence analyze incremental | `IntelligenceRuntimeOrchestrator.analyze_incremental()` | ✅ |
| Staleness monitor at scale | `platform/fleet_staleness.py` | ✅ |
| Load test report v1 | `phase6/evidence/p6-3-fleet-load-report.json` | ✅ |
| Fleet config | `VenrukConfig.fleet` (`parallel_workers`, budgets) | ✅ |
| Fleet analyze job API | `POST /jobs/fleet-analyze` | ✅ |

## Targets

| Metric | Target | Gate |
|---|---|---|
| 500-repo fleet analyze | < 60s (mocked analyze) | `test_fleet_batch_parallel_p6_3.py` |
| Incremental re-analyze | < 1 min | `test_analyze_incremental_p6_3.py` |
| 500-repo staleness eval | < 5s (index-only) | `test_fleet_staleness_p6_3.py` |

## Bottlenecks (load report v1)

1. **job_orchestrator** — ThreadPoolExecutor bounded by `fleet.parallel_workers` (default 8).
2. **store_index** — Staleness monitor reads `index.json` only; no full scan artifact load.
3. **analyze_incremental** — `scan=False` skips Discovery/Scanner stages; Gen1–Gen3 only.

## Tests

```bash
pytest tests/unit/app/test_fleet_batch_parallel_p6_3.py \
  tests/unit/app/test_analyze_incremental_p6_3.py \
  tests/unit/platform/test_fleet_staleness_p6_3.py -v
```

## Next: P6-4

Background job queue (Redis/SQS-class), SaaS tenant job isolation, hourly fleet snapshots.
