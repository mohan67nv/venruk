# ADR-017: Incremental Scan Cache Invalidation (Phase 6 / P6-2)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-E1 / P6-2 — git-aware incremental scan, sub-2min incremental target

## Decision

1. File-level findings cache lives in `.venruk/cache.json` (existing `CacheManager`).
2. Cache records **`git_commit`** (full SHA prefix) at save time via `get_current_commit()`.
3. On each scan, **DiscoveryStage** calls `invalidate_if_commit_changed()` before cache lookup.
4. When commit changes, the entire file cache is cleared — conservative but correct for branch switches and rebases.
5. Incremental scan scope uses:
   - `ScanMode.CHANGED` + `changed_only=True` for git working-tree deltas, or
   - content-hash delta via `get_modified_files()` when not in changed-only mode.
6. `ScanService.scan_incremental()` is the application entry point; W-E1 `persist_scan()` unchanged.

## Non-goals (P6-3+)

- Cross-commit finding fingerprint merge (Y32 handles entity identity, not scan cache)
- Distributed cache (Redis) — Phase 6 worker queue (P6-4)

## References

- [PHASE6_ARCH_BLUEPRINT.md](../architecture/03-integration/phase6/PHASE6_ARCH_BLUEPRINT.md)
- `src/venruk/core/cache.py`
- `src/venruk/app/incremental_scan.py`
