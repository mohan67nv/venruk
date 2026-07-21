# P-06 Wave 1 — Persistence + CI truth — START

**Date:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Wave 0 exit:** [WAVE0_EXIT.md](./WAVE0_EXIT.md)

---

## Wave 1 deliverables

| ID | Deliverable | Status | Evidence |
|----|-------------|--------|----------|
| H-01 | Postgres indexes implemented | ✅ | `store/_postgres_indexes.py` — findings, scans, workspace, deployment |
| H-02 | Index + RLS regression tests | ✅ | `test_postgres_indexes.py`, `test_postgres_rls.py` |
| H-03 | Gate-path Ruff burn-down | ✅ | `lint-gate-paths.txt` + store paths; `make lint-gate` / `format-check-gate` green |
| H-04 | Full `pytest tests/` stable | ✅ Gate green | `make check` — 6 gate failures fixed |

---

## H-01 summary

- `PostgresFindingIndex` — load_scan + hot-findings ranking; filesystem fallback when `DATABASE_URL` unset
- `PostgresScanSnapshotIndex` — SQL over `venruk_scans` without full payload hydration
- `PostgresDeploymentIndex` / `PostgresWorkspaceIndex` — tenant-scoped rollups from scan payloads

**Exit gate (partial):** Zero `NotImplementedError` in `_postgres_indexes.py` ✅ · Gate-path Ruff ✅

---

## H-03 summary

- Expanded `lint-gate-paths.txt` / `format-gate-paths.txt` with `_postgres.py`, `_postgres_indexes.py`, `test_postgres_indexes.py`
- Added `test_postgres_indexes.py` to `test-gate-paths.txt`
- Formatted `test_repository_graph_lenses.py` (gate devex path)
- `make lint-gate` + `make format-check-gate` green ✅

**Note:** `make check` still fails on `test-gate` (6 architecture/face/product failures → H-04).

---

## H-04 summary

- Architecture tier tests aligned with entitlements manifest (PRO/Team adaptive)
- `ImportGraph` promoted to `venruk.intelligence.import_graph` (product import law)
- `check-face-bundle.mjs` reads `.next/app-build-manifest.json`; budget baseline 160 kB
- **`make check` green** ✅

---

## Verification

```bash
uv run pytest tests/unit/store/test_postgres_indexes.py tests/unit/store/test_postgres_rls.py -q
grep NotImplementedError src/venruk/store/_postgres_indexes.py  # expect no matches
make lint-gate format-check-gate
```

---

END
