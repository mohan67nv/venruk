# Venruk Engineering Dashboard

![risk](https://img.shields.io/badge/risk-80_100-brightgreen.svg) ![ci](https://img.shields.io/badge/ci-passing-brightgreen.svg) ![lint](https://img.shields.io/badge/lint-3663-informational.svg) ![recall](https://img.shields.io/badge/recall-100_25-informational.svg) ![taint](https://img.shields.io/badge/taint-100_25-informational.svg)

**Repo** `codeCTO` · **Branch** `dev` · **Commit** `85263d2` · **Generated** 2026-06-28 01:21 UTC

## 🧠 Engineering Brief

> **Engineering posture is healthy. Wave B preparation in progress.**
>
> - All five CI gates are passing; benchmark suite holds at target recall.
> - Technical debt unchanged since the last snapshot.
> - Lint debt: 3663 (2397 auto-fixable).
> - Taint coverage at 100.0% on T1 corpus.

## 🎯 Decision Queue

| # | Action | Effort | Confidence | Severity |
|---|---|:---:|:---:|:---:|
| 1 | **Auto-fix 2397 lint issues (~65% of debt)**<br/>`ruff check --fix src/ tests/`<br/><sub>High-leverage cleanup; safe across the codebase.</sub> | XS | high | 🟡 |
| 2 | **Burn down 1163 issues to reach MRP-06 milestone**<br/><sub>Next milestone target is 2500; currently at 3663.</sub> | M | medium | 🟡 |
| 3 | **Triage 778 issues in intelligence/**<br/><sub>The intelligence package is the largest remaining debt cluster.</sub> | L | medium | 🟡 |

## 📊 Risk Delta & 📈 Indicators

**Since snapshot at 2026-06-28** — `+0` introduced · `−0` fixed · `↑0` regressed

| Indicator | Value | Trend | |
|---|---:|:---:|:---:|
| Lint debt | **3663** | ► | 🟢 |
| Scanner recall | **100%** | ► | 🟢 |
| Taint coverage | **100.0%** | ► | 🟢 |
| CI gates | **5/5** | ► | 🟢 |

<details><summary>Indicator explanations</summary>

- **Lint debt** — Total ruff violations across src/ and tests/. 2397 are auto-fixable.
- **Scanner recall** — Recall against benchmark manifest v4 (16 samples). Gate at 60%.
- **Taint coverage** — Reachable paths covered: 3/3.
- **CI gates** — Number of CI gates currently passing: lint, format, typecheck, regression, benchmark.

</details>

## 📉 Burn-down Trend

```mermaid
xychart-beta
  title "Lint debt over time"
  x-axis [T-16, T-15, T-14, T-13, T-12, T-11, T-10, T-9, T-8, T-7, T-6, T-5, T-4, T-3, T-2, T-1]
  y-axis "Total issues" 0 --> 4163
  line [3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663, 3663]
```

**Milestones**

| Milestone | Target | Gap |
|---|---:|---:|
| MRP-04 | 3663 | 0 |
| MRP-06 | 2500 | 1163 |
| MRP-08 | 1000 | 2663 |
| Wave C | 0 | 3663 |

---

<sub>Schema `1.0.0` · Density `standard` · Profile `developer` · Regenerate with `python scripts/venruk_dashboard.py`</sub>