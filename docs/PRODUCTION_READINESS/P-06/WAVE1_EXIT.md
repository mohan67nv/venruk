# P-06 Wave 1 — Persistence + CI truth — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Start tracker:** [WAVE1_START.md](./WAVE1_START.md)

---

## Wave 1 deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| H-01 | Postgres indexes implemented | ✅ |
| H-02 | Index + RLS regression tests | ✅ |
| H-03 | Gate-path Ruff burn-down | ✅ |
| H-04 | `make check` / test-gate stable | ✅ |

---

## H-04 fixes (gate test failures)

| Failure cluster | Fix |
|-----------------|-----|
| Tier composition (PRO/Team) | Align architecture tests with entitlements manifest (`adaptive_composition: true`) |
| Product import law (diagram_generator) | Move `ImportGraph` to `venruk.intelligence.import_graph` |
| Face bundle budget | Fix manifest path (`.next/`), route `/engineering/page`, baseline 160 kB |

---

## Verification

```bash
make check
make lint-gate format-check-gate
uv run pytest tests/unit/store/test_postgres_indexes.py -q
grep NotImplementedError src/venruk/store/_postgres_indexes.py  # no matches
```

**Run 2026-07-21:** `make check` green (test-gate 1616 passed, 4 skipped, 2 xfailed).

---

## Next wave

**Wave 2 — Governance + settings UI:** H-05 domain policy, H-06 suppressions BFF, H-07/H-08 M022/M036 UI.

---

END
