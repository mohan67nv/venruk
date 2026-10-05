# P6-2 evidence — Incremental scan cache (W31–32)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E1

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| ADR-017 commit SHA invalidation | `docs/adr/ADR-017-incremental-scan-cache.md` | ✅ |
| Git-aware incremental scan | `ScanService.scan_incremental()`, DiscoveryStage | ✅ |
| Parallel scanner pool | `ScannerStage` + `scan.parallel_workers` (default 4) | ✅ |
| Hot findings index | `store/_hot_findings.py`, sidecar on persist | ✅ |
| Monorepo benchmark gate | `phase6/evidence/p6-2-monorepo-benchmark.json` | ✅ |

## W-E1 verification

ScanService `persist_scan()` remains the single write path — confirmed in `tests/integration/test_scan_store_wiring.py`.

## Targets

| Metric | Target | Gate |
|---|---|---|
| Full monorepo scan | < 5 min | `test_monorepo_benchmark_p6_2.py` |
| Incremental scan | < 2 min | P6-3 fleet incremental |

## Tests

```bash
pytest tests/unit/platform/test_incremental_cache_p6_2.py \
  tests/unit/store/test_hot_findings_index_p6_2.py \
  tests/unit/app/test_scan_incremental_p6_2.py \
  tests/performance/test_monorepo_benchmark_p6_2.py -v
```

## Next: P6-3

Parallel fleet analyze (50→500 repos), intelligence re-analyze incremental.
