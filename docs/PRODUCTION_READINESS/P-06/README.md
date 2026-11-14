# Sprint P-06 — Backend Production Hardening

**Status:** **IN PROGRESS** (Wave 0 ✅ 2026-07-21 — Wave 1 next)  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md) — read this first  
**Start tracker:** [P-06_START.md](./P-06_START.md)  
**Exit record:** *(create at sprint close)* `SPRINT_EXIT.md`  
**Master plan:** [§ P-06](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-06--backend-production-hardening)  
**Intel schema spec:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)  
**P-05 exit:** [P-05/SPRINT_EXIT.md](../P-05/SPRINT_EXIT.md)  
**Live status:** [01_LIVE_EXECUTION_STATUS.md](../01_LIVE_EXECUTION_STATUS.md)

---

## Sprint goal

Harden platform runtime for multi-tenant production — Postgres, policy, billing, workers, **entitlements enforcement**, full CI truth.

**Rule:** Depth only — no new product capabilities ([02_BACKEND_PROGRAM.md](../02_BACKEND_PROGRAM.md)).

---

## Waves

| Wave | Focus | Tracker |
|------|-------|---------|
| 0 | Kickoff (E2E, export gap, baseline) | [WAVE0_EXIT.md](./WAVE0_EXIT.md) ✅ |
| 1 | Persistence + CI truth | H-01…H-04 |
| 2 | Governance + settings UI (M022, M036) | H-05…H-08 |
| 3 | Billing + entitlements | H-09…H-12 |
| 4 | API standards + platform ops (M012) | H-13…H-18 |
| 5 | INTEL Bucket 2 | B2-1, B2-2, B2-8 |

Full node list: [SCOPE_GRAPH.md](./SCOPE_GRAPH.md).

---

## Master-plan deliverables (summary)

1. Postgres indexes (`_postgres_indexes.py`)
2. Domain-scoped policy (`governance/ci_policy.py`)
3. Billing / Stripe sync + entitlement middleware
4. API standards (RFC 9457, correlation ID)
5. Governance BFF + suppressions UI (M022, M036)
6. Platform ops face mode (M012)
7. **`make check-full` green**

---

## INTEL Bucket 2 — approved scope (parallel)

**Approved:** 2026-07-21. Shapes per [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md).

| ID | Deliverable | Modules |
|----|-------------|---------|
| **INTEL-B2-1** | Attribution envelope on audit + execution events | `trust/audit.py`, `product/execution/session.py` |
| **INTEL-B2-2** | `OutcomeRecord.learning_metadata` extensions | `product/learning/models.py`, `store.py` |
| **INTEL-B2-8** | `intent_id` + `external_ref` | `knowledge_objects.py`, `learning/models.py` |

### Entitlements commitment

Begin wiring tier gates — **complete in P-08**. No unenforced tiers at GA.

---

## Verification (target at sprint exit)

```bash
make check-full
make check && make test-gate
uv run pytest tests/ -q
uv run pytest tests/unit/store/ tests/unit/platform/ tests/unit/trust/ \
  tests/unit/product/learning/ tests/unit/product/execution/ -q
make face-e2e
```

---

## Exit targets (from live dashboard)

| Track | P-05 exit | P-06 target |
|-------|----------:|------------:|
| Backend | 88% | 94% |
| Integration | 78% | 82% |
| Overall | 86% | 88% |

---

END
