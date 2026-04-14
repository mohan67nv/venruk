# Phase 5 Performance Budgets

**Status:** ✅ Contractual (frozen with Blueprint v1.0.0)  
**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](PHASE5_ARCH_BLUEPRINT.md)  
**Enforcement:** [tests/benchmarks/phase5/README.md](../../../../tests/benchmarks/phase5/README.md)

---

## Principles

1. Budgets are **maximums** at p95 unless noted
2. Measured on reference repos in [PHASE5_VALIDATION_PLAN.md](../../../validation/PHASE5_VALIDATION_PLAN.md)
3. CI harness fails on regression >10% without ADR waiver
4. Enterprise stretch goals are Phase 6 scale targets — not P5-1 blockers

---

## Scan latency

| Profile | Repo class | Files | Quick scan | Full scan |
|---|---|---:|---|---|
| Solo | Small | ≤50 | **≤30s** | **≤2 min** |
| Team | Medium | ≤5,000 | **≤3 min** | **≤5 min** |
| Org | Large | ≤50,000 | **≤8 min** | **≤15 min** |
| Enterprise | Monorepo | ≤200,000 | **≤20 min** | **≤30 min** |

**Incremental scan (cached):** ≤50% of full scan budget.

---

## CI / GitHub Check latency

| Stage | Team+ p95 | Enterprise p95 |
|---|---|---|
| Webhook receipt → worker start | ≤10s | ≤5s |
| Scan + persist + Gen1 analyze | ≤5 min | ≤3 min |
| Policy evaluation | ≤5s | ≤2s |
| Check Run published | ≤6 min total | ≤4 min total |
| Gen4 PR review comments (optional) | +45s | +30s |

---

## Dashboard

| Operation | Budget |
|---|---|
| Initial page load (store-backed) | **≤2s** p95 |
| Fleet view (50 repos) | **≤3s** p95 |
| Trend chart render | **≤1s** after data fetch |
| Copilot chat first token | **≤3s** (provider dependent) |

---

## Search

| Mode | Budget |
|---|---|
| Sourcegraph connector query | **≤3s** p95 |
| Local fallback grep/symbol | **≤5s** p95 (medium repo) |

---

## Runtime bridge

| Operation | Budget |
|---|---|
| Webhook ingest → normalized incident | **≤500ms** |
| Correlation → outcome record | **≤5s** p95 |
| Deploy SHA → scan lookup | **≤1s** |

---

## Copilot (Gen4 — Phase 5 surfaces)

| Operation | Budget |
|---|---|
| Explain finding (CLI/MCP) | **≤15s** p95 |
| PR review full diff (medium PR) | **≤45s** p95 |
| Dashboard chat turn | **≤20s** p95 |

---

## Memory

| Worker | Soft limit | Hard cap |
|---|---|---|
| Scan worker (medium repo) | 2 GB | **4 GB** |
| Scan worker (monorepo) | 4 GB | **8 GB** |
| API server | 512 MB | 1 GB |
| GitHub App worker | 1 GB | 2 GB |

---

## Regression policy

| Event | Action |
|---|---|
| Harness exceeds budget in CI | Fail PR; file perf regression issue |
| >10% regression vs baseline | Block merge until fixed or ADR waiver |
| New epic adds surface | Add budget row here before implementation |

---

## Baseline capture

Sprint P5-1 establishes baselines via harness on **small** and **medium** synthetic fixtures. Monorepo baselines captured in P5-10.
