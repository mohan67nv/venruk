# Sprint P-06 — Backend Production Hardening

**Status:** **PLANNED** (starts after P-05 exit)  
**Master plan:** [§ P-06](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-06--backend-production-hardening)  
**Intel schema spec:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)

---

## Sprint goal

Harden platform runtime for multi-tenant production — Postgres, policy, billing, workers, **entitlements enforcement**, full CI truth.

---

## Master-plan deliverables (summary)

1. Postgres indexes (`_postgres_indexes.py`)
2. Domain-scoped policy (`governance/ci_policy.py`)
3. Billing / Stripe sync + entitlement middleware
4. API standards (RFC 9457, correlation ID)
5. Governance BFF + suppressions UI (M022, M036)
6. Platform ops face mode (M012)
7. **`make check-full` green**

Full list: master plan § P-06.

---

## INTEL Bucket 2 — approved scope (parallel schema work)

**Approved:** 2026-07-21 (founder + Claude). Budget not a constraint — implement **complete** forward-compatible shapes per [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md).

| ID | Deliverable | Modules | Unlock |
|----|-------------|---------|--------|
| **INTEL-B2-1** | Attribution envelope `attribution/1.0` on audit + execution + remediation events | `trust/audit.py`, `product/execution/session.py`, `fixes/autonomous.py` | A2, B4, B6, M2 |
| **INTEL-B2-2** | `OutcomeRecord.learning_metadata` risk/incident/path extensions | `product/learning/models.py`, `store.py` | A1, B1, PV-03 |
| **INTEL-B2-8** | `intent_id` + `external_ref` (GitHub Issues first) | `knowledge_objects.py`, `learning/models.py` | B2, C6 |

### P-06 entitlements commitment (founder decision)

Begin wiring tier gates — **complete in P-08**:

- Copilot kernel: enforce `ai_ask_monthly` / `venruk_ai` before model call
- Execution / fix: existing tier guards extended
- Document enforcement matrix in `platform/entitlements.py` docstring + tests

**No unenforced tiers at GA.**

### Product positioning (P-06)

- **Market PC-06 Execution** as the customer-facing fix loop (fix-with-proof)
- PC-03 facade remains API-compatible; label internal/legacy in docs — merge post-GA

---

## Acceptance (INTEL additions)

- [ ] Attribution round-trip on `scan.created`, `execution.outcome.recorded`, remediation transition fixtures
- [ ] Outcome metadata extensions optional — old records still load
- [ ] Intent `external_ref` with `system: github_issues` parses in unit test
- [ ] Entitlement unit tests for copilot gate path (stub or enforce per flag)

---

## Dependencies

P-00 CI baseline · parallel with P-05 Wave 3 completion

---

END
