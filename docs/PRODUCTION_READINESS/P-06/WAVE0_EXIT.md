# P-06 Wave 0 — Sprint kickoff — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Sprint:** P-06 (Wave 0 only — Wave 1 persistence + CI truth next)

---

## Wave 0 deliverables

| ID | Deliverable | Status | Evidence |
|----|-------------|--------|----------|
| W0-01 | Commit Playwright E2E harness + segment guard | ✅ | `2271d2c` — `e2e/fixtures.ts`, `WorkspaceShell.tsx`, `playwright.config.ts` |
| W0-02 | Export `BlueprintEngine` in `venruk.product.knowledge` | ✅ | `product/knowledge/__init__.py` import; k2 tests collect |
| W0-03 | Record `check-full` + Ruff baseline | ✅ | See verification table below |
| W0-04 | Live status → P-06 in progress | ✅ | `01_LIVE_EXECUTION_STATUS.md` |

---

## Verification (baseline run 2026-07-21)

| Gate | Command | Result |
|------|---------|--------|
| PR gate | `make check` | ❌ `format-check-gate` — 1 file (`test_repository_graph_lenses.py`) |
| Full lint | `uv run ruff check src tests` | ❌ **4559** errors (2351 auto-fixable) |
| Format | `make format-check` | ❌ 1325 files would reformat |
| Typecheck | `make typecheck` | ❌ 620 errors in 198 files |
| Unit + integration | `make test` | ❌ **9 failed**, 7395 passed, 4 skipped |
| k2 knowledge | `pytest tests/unit/product/knowledge/test_knowledge_phase_k2_green.py` | ✅ 8 passed |
| Face E2E | `make face-e2e` | ⚠️ **21 passed**, 1 skipped, **1 failed** (engineering brief warm-up flake) |

### `make check-full` summary

`check-full` = lint + format-check + typecheck + test. **Not green** at Wave 0 exit — expected; burn-down is Wave 1+ (H-03 gate-path Ruff, sprint exit target full green).

### Notable test failures (carry to Wave 1 / H-04)

- Architecture import-law tests (3)
- Phase 5 benchmark latency (3)
- `test_face_bundle_budget_green`, `test_tier_gate_pro_gets_static_composition`, persona matrix (2)

---

## Next wave

**Wave 1 — Persistence + CI truth:** H-01 Postgres indexes, H-02 RLS/index tests, H-03 gate-path Ruff, H-04 pytest stability.

---

END
