# Technical Debt Dashboard

**Generated:** 2026-06-27T20:33:57.337158+00:00  
**Wave:** A complete / B prep

> Regenerate: `uv run python scripts/tech_debt_dashboard.py`

## Lint

| Metric | Value |
|---|---|
| Total issues | 0 |
| Auto-fixable (approx) | 0 |
| Manual review (approx) | 0 |

### Top categories

| Code | Count |
|---|---|

## Benchmark

| Metric | Value |
|---|---|
| Manifest v4 samples | 16 |
| Recall | 100.0% |
| Gate minimum | 60.0% |

## Taint coverage (T1 corpus)

| Metric | Value |
|---|---|
| Sources discovered | 3 |
| Sinks discovered | 3 |
| Reachable paths | 3 |
| Covered paths | 3 |
| Coverage | 100.0% |

## CI gates

- **`make check`:** lint-gate + format-gate + test-gate + benchmark-scanner + typecheck-gate
- **`make check-full`:** lint + format-check + typecheck + test (full repo target MRP-08)
- **Workflow:** `.github/workflows/venruk-check.yml`
