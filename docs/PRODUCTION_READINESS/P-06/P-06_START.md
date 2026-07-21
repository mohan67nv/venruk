# P-06 — started

**Date:** 2026-07-21  
**Sprint:** P-06 Backend Production Hardening  
**Scope:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Master plan:** [§ P-06](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-06--backend-production-hardening)  
**P-05 exit:** [P-05/SPRINT_EXIT.md](../P-05/SPRINT_EXIT.md)

---

## Sprint goal

Harden the **platform runtime** for multi-tenant production — Postgres, policy, billing seam, entitlements enforcement (start), API contracts, workers, and **`make check-full` green**.

**North-star:** SaaS backend survives real org load without data leaks.

**Exit targets:** Backend **88% → 94%** · Integration **78% → 82%** · Overall **86% → 88%**

---

## Wave tracker

| Wave | Focus | Target exit | Status |
|------|-------|-------------|--------|
| 0 | Kickoff — E2E commit, BlueprintEngine export, baseline | [WAVE0_EXIT.md](./WAVE0_EXIT.md) | ✅ Complete |
| 1 | Persistence + CI truth (H-01…H-04) | [WAVE1_START.md](./WAVE1_START.md) | ◻ **In progress** (H-01/H-02 ✅) |
| 2 | Governance + settings UI (H-05…H-08) | [WAVE2_EXIT.md](./WAVE2_EXIT.md) | ◻ Planned |
| 3 | Billing + entitlements (H-09…H-12) | [WAVE3_EXIT.md](./WAVE3_EXIT.md) | ◻ Planned |
| 4 | API standards + platform ops (H-13…H-18) | [WAVE4_EXIT.md](./WAVE4_EXIT.md) | ◻ Planned |
| 5 | INTEL Bucket 2 (B2-1, B2-2, B2-8) | folded into sprint exit | ◻ Planned |

---

## Wave 0 — first actions

| ID | Deliverable | Status |
|----|-------------|--------|
| W0-01 | Commit Playwright E2E fixes + `WorkspaceShell` segment guard | ✅ `4a6b623` |
| W0-02 | Export `BlueprintEngine` in `venruk.product.knowledge` | ✅ |
| W0-03 | Record `make check-full` + Ruff baseline | ✅ [WAVE0_EXIT.md](./WAVE0_EXIT.md) |
| W0-04 | Flip `01_LIVE_EXECUTION_STATUS.md` → P-06 in progress | ✅ |

---

## Must-ship vs stretch (3-week budget)

| Must-ship | Stretch |
|-----------|---------|
| H-01 Postgres indexes | H-18 M012 platform ops (full fidelity) |
| H-03 Gate-path lint green | H-14 full OpenAPI pass |
| H-05 Domain policy + tests | H-17 worker DLQ UI |
| H-09 Billing adapter + staging Stripe test | PR-03 sandbox MVP |
| H-13 RFC 9457 + correlation ID | Full-repo Ruff |
| INTEL B2-1, B2-2, B2-8 | H-15 rate limiting |
| `make check-full` green | — |

---

## Mock registry (face surfaces in P-06)

| Mock | Surface | Wave |
|------|---------|------|
| **M012** | Platform ops — `/engineering?mode=platform` | 4 |
| **M022** | Policy rules editor — `/settings/policies` | 2 |
| **M036** | Suppression manager — `/settings/suppressions` | 2 |

---

## Verification (running)

```bash
make check-full
make check && make test-gate
uv run pytest tests/ -q
make face-e2e
```

INTEL slice:

```bash
uv run pytest tests/unit/trust/ tests/unit/product/learning/ tests/unit/product/execution/ -q
```

---

## Risks (watch)

| Risk | Mitigation |
|------|------------|
| Scope vs 3 weeks | Must-ship table above; defer stretch to P-08 |
| Stripe keys absent | Adapter + test-mode integration only |
| Postgres migration | Forward-only Alembic |
| Query engine creep | Implement existing interface only |

---

END
