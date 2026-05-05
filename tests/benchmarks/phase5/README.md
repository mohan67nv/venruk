# Phase 5 CI Scan SLA Benchmark Harness

**Epic:** P5-E1 (foundation)  
**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](../../../docs/architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md)  
**Budgets:** [PHASE5_PERFORMANCE_BUDGETS.md](../../../docs/architecture/03-integration/phase5/PHASE5_PERFORMANCE_BUDGETS.md)

---

## Purpose

Establish **baseline scan timings** on reference fixtures and enforce contractual SLA budgets in CI.

Sprint P5-1 delivers the harness only — not full rule pack expansion.

---

## Running locally

```bash
pytest tests/benchmarks/phase5/ -v -m phase5_sla
```

## CI

Runs on every PR via `pytest tests/benchmarks/phase5/` (fast fixtures only).

---

## Fixtures

| Fixture | Path | Target budget (quick scan) |
|---|---|---|
| Small | `fixtures/small/` | ≤30s |
| Medium | `fixtures/medium/` (generated in test) | ≤180s (relaxed CI: ≤300s) |

---

## Output

P5-1 harness measures **discovery + scanning** stages (scanner SLA path). Full pipeline SLA (including correlation) is validated in P5-2 after correlation wiring fix.

Future: JSON artifact upload to CI for trend tracking (P5-2).

---

## Regression policy

>10% regression vs recorded baseline requires investigation before merge.
