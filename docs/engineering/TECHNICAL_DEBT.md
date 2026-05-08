# Technical Debt Register

**Owner:** Platform Engineering  
**Last updated:** 2026-06-27  
**Dashboard:** [TECH_DEBT_DASHBOARD.md](./TECH_DEBT_DASHBOARD.md) (regenerate via `uv run python scripts/tech_debt_dashboard.py`)

Single source of truth for repository-wide lint and quality debt. Scoped CI (`make check`) enforces cleanliness on **new/changed gate paths only** until burn-down completes.

---

## Current snapshot

| Metric | Value | As of |
|---|---|---|
| Total Ruff issues (`src/` + `tests/`) | ~3,906 | 2026-06-27 |
| Auto-fixable (approx) | ~1,989 | 2026-06-27 |
| Manual review (approx) | ~1,917 | 2026-06-27 |
| Gate recall (OWASP manifest) | 100% / 60% min | MRP-04 |
| Taint T1 coverage | 100% | MRP-04 |

---

## Lint categories (top debt)

| Code | Description | Approx count | Owner | Risk | Cleanup milestone | Status |
|---|---|---:|---|---|---|---|
| F401 | Unused imports | 659 | Platform | Low | MRP-06 auto-fix batch | Open |
| I001 | Import ordering | 528 | Platform | Low | MRP-06 auto-fix batch | Open |
| UP037 | Quoted annotations (pyupgrade) | 522 | Platform | Low | MRP-06 auto-fix batch | Open |
| N802 | Invalid function name (tests) | 325 | Intelligence | Low | MRP-07 frozen test review | Ignored in `ruff.toml` |
| W293 | Blank line whitespace | 294 | Platform | Low | MRP-06 auto-fix batch | Open |
| TC001 | Typing-only first-party import | 179 | Platform | Medium | MRP-07 | Partial ignore |
| N801 | Invalid class name (tests) | 177 | Intelligence | Low | MRP-07 frozen test review | Ignored in `ruff.toml` |
| F841 | Unused variable | 142 | Platform | Low | MRP-06 | Open |
| TC003 | Typing-only stdlib import | 101 | Platform | Medium | MRP-07 | Open |
| E702 | Multiple statements (semicolon) | 92 | Legacy | Medium | MRP-08 | Open |

Full statistics: `ruff check src/ tests/ --statistics`

---

## Documented ignores (`ruff.toml`)

| Path pattern | Rules | Reason | Removal milestone |
|---|---|---|---|
| `tests/unit/intelligence/**` | N801, N802, N803, N806 | Frozen GA test naming | MRP-07 (rename RFC) |
| `src/venruk/intelligence/**` | N80x, TC001, TC003 | Legacy intelligence package | MRP-06 → MRP-08 |
| `tests/benchmark/test_ga71_benchmarks.py` | N802 | SLA harness naming | MRP-08 |
| `docs/platform_qualification/fixtures/**` | F401, F841 | Seeded fixture scripts | MRP-08 |

Every ignore MUST have a row in this table before merging.

---

## Burn-down targets by wave

| Milestone | Lint target | Test target | Typecheck target |
|---|---|---|---|
| **MRP-04** (done) | Gate paths: F,E,W,I clean | 47 scoped regression tests | 3 modules (external, taxonomy, workspace) |
| **MRP-05** | + `src/venruk/app/`, `pipeline/` | + orchestrator integration | + scan pipeline |
| **MRP-06** | + core modules (`core/`, `stages/`) | + CLI full suite | + `core/` |
| **MRP-07** | + intelligence (remove N ignores) | Re-enable dedup tests | + intelligence |
| **MRP-08** | Full `src/` + `tests/` zero errors | Full pytest green | Full `src/venruk` |
| **Final** | `make check` == `make check-full` | No exclusions | Strict mypy repo-wide |

---

## Scoped CI exit criteria

The scoped gate is **temporary**. Remove it when ALL of:

1. Repository-wide `ruff check src/ tests/` passes with zero errors  
2. Full `pytest tests/` passes with zero failures  
3. `mypy src/venruk` passes strict mode  
4. `make check` and `make check-full` are equivalent  
5. [EXCLUDED_TESTS.md](./EXCLUDED_TESTS.md) has zero open entries  

Until then, **new code in gate paths must be clean** under essential rules (F, E, W, I) plus format and benchmark gates.

---

## Related documents

- [ONBOARDING.md](./ONBOARDING.md) — contributor workflow  
- [EXCLUDED_TESTS.md](./EXCLUDED_TESTS.md) — test exclusions register  
- [WAVE_A_EXECUTION.md](../platform_improvement/waves/WAVE_A_EXECUTION.md) — CI expansion roadmap  
- [ruff.toml](../../ruff.toml) — lint configuration and per-file ignores  
