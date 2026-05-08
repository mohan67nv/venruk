# Venruk Engineering Dashboard

![risk](https://img.shields.io/badge/risk-80_100-brightgreen.svg) ![ci](https://img.shields.io/badge/ci-passing-brightgreen.svg) ![lint](https://img.shields.io/badge/lint-3663-informational.svg) ![recall](https://img.shields.io/badge/recall-100_25-informational.svg) ![taint](https://img.shields.io/badge/taint-100_25-informational.svg)

**Repo** `codeCTO` · **Branch** `dev` · **Commit** `9a7aff8` · **Generated** 2026-06-27 23:29 UTC

## 🧠 Engineering Brief

> **Engineering posture is healthy. Wave B preparation in progress.**
>
> - All five CI gates are passing; benchmark suite holds at target recall.
> - Technical debt rose by 3663 since the last snapshot.
> - Lint debt: 3663 (2397 auto-fixable).
> - Taint coverage moved +100.0% to 100.0%.

## 🎯 Decision Queue

| # | Action | Effort | Confidence | Severity |
|---|---|:---:|:---:|:---:|
| 1 | **Auto-fix 2397 lint issues (~65% of debt)**<br/>`ruff check --fix src/ tests/`<br/><sub>High-leverage cleanup; safe across the codebase.</sub> | XS | high | 🟡 |
| 2 | **Burn down 1163 issues to reach MRP-06 milestone**<br/><sub>Next milestone target is 2500; currently at 3663.</sub> | M | medium | 🟡 |
| 3 | **Triage 778 issues in intelligence/**<br/><sub>The intelligence package is the largest remaining debt cluster.</sub> | L | medium | 🟡 |

## 📊 Risk Delta & 📈 Indicators

**Since snapshot at 2026-06-27** — `+3663` introduced · `−0` fixed · `↑0` regressed

| Indicator | Value | Trend | |
|---|---:|:---:|:---:|
| Lint debt | **3663** | ▲ 3663 | 🔴 |
| Scanner recall | **100%** | ► | 🟢 |
| Taint coverage | **100.0%** | ▲ 100.0% | 🟢 |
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
  x-axis [T-5, T-4, T-3, T-2, T-1]
  y-axis "Total issues" 0 --> 4163
  line [3663, 3663, 3663, 0, 3663]
```

**Milestones**

| Milestone | Target | Gap |
|---|---:|---:|
| MRP-04 | 3663 | 0 |
| MRP-06 | 2500 | 1163 |
| MRP-08 | 1000 | 2663 |
| Wave C | 0 | 3663 |

## 🔬 Forensic Detail

### Risk score math

| Component | Value |
|---|---:|
| Base | `+100` |
| Lint debt penalty | `-43` |
| Scanner recall bonus | `+8` |
| CI gates passing (5/5) | `+15` |
| **Total** | **80** |

### Top lint categories

| Code | Label | Count |
|---|---|---:|
| `F401` | Unused imports | 659 |
| `I001` | Import order | 528 |
| `UP037` | Quoted annotations | 522 |
| `W293` | Blank-line whitespace | 294 |
| `N802` | Test method naming | 242 |
| `TC001` | Typing imports | 171 |
| `F841` | Unused variables | 142 |
| `E702` | Multi-statement lines | 92 |
| `TC003` | Typing stdlib imports | 84 |
| `UP042` | Str-enum migration | 82 |

### CI gates

| Gate | Status |
|---|:---:|
| `lint-gate` | ✅ |
| `format-gate` | ✅ |
| `typecheck-gate` | ✅ |
| `regression-tests` | ✅ |
| `benchmark` | ✅ |

### External runners

| Runner | Installed | Enabled |
|---|:---:|:---:|
| `semgrep` | ✅ | ✅ |
| `trivy` | ⬜ | ⬜ |
| `gitleaks` | ⬜ | ⬜ |

---

<sub>Schema `1.0.0` · Density `forensic` · Profile `developer` · Regenerate with `python scripts/venruk_dashboard.py`</sub>