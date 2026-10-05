# PQP-7 Security Qualification — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **85/100**, certification **PASS** (upgraded after JWT/RBAC)  
**Goal:** Close V1 gaps; schedule third-party validation; reach **≥ 92/100**.

**Duration:** 4 two-week sprints (8 weeks)  
**Team assumption:** 1 security engineer + 1 backend engineer

**Risk register cross-ref:** R-004 (dashboard auth — mitigated in code, verify in IF IS3)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P7-G7-01 | V1 | Pen test not scheduled | P7-S0, P7-S1 | Open |
| P7-G7-02 | V1 | OIDC/SSO not integrated (JWT bridge only) | P7-S2 | Open |

**PQP-6 cross-ref:** Infrastructure review flagged dashboard auth, tenant isolation, webhook auth — tracked in IF plan; PQP-7 verifies security outcomes.

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P7-E1 | Pen test program | P7-S0, P7-S1 |
| P7-E2 | Identity federation security review | P7-S2 |
| P7-E3 | Continuous security assurance | P7-S3 |
| P7-E4 | PQP-7 re-qualification | P7-S3 |

---

## Sprint P7-S0 (Weeks 1–2) — Pen test scope

| Task | Deliverable | Finding |
|---|---|---|
| Define pen test scope (API, dashboard, webhooks, store) | scope doc | P7-G7-01 |
| Engage third-party vendor or internal red team | schedule | P7-G7-01 |
| Threat model update from PQP-6 infra findings | threat model v2 | P7-G7-01 |

**Exit:** Pen test scheduled with dated report target.

---

## Sprint P7-S1 (Weeks 3–4) — Pen test execution + remediation

| Task | Deliverable | Finding |
|---|---|---|
| Execute pen test on staging environment | report | P7-G7-01 |
| Remediate critical/high findings | tickets | P7-G7-01 |
| Bandit + dependency scan in CI (verify green) | CI gate | P7-G7-01 |

**Exit:** Pen test complete; no open critical findings.

---

## Sprint P7-S2 (Weeks 5–6) — SSO security review

| Task | Deliverable | Finding |
|---|---|---|
| Security review of OIDC flow (shared P4-S1) | review doc | P7-G7-02 |
| Verify JWT validation, RBAC enforcement on all API routes | test suite | P7-G7-02 |
| Webhook HMAC/auth (cross-ref IF IS3) | security test | P7-G7-02 |

**Exit:** Identity model passes security sign-off.

---

## Sprint P7-S3 (Weeks 7–8) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run 6 security test suites + new auth tests | evidence v2 |
| Trust center stub with pen test summary | docs |
| PQP7_CLEARANCE.md | sign-off |

**Target score:** ≥ 92/100

---

## Master plan sync

| PQP-7 | Sync with | Reason |
|---|---|---|
| P7-S1 pen test | PQP-6 ES11 | Trust center |
| P7-S2 OIDC | PQP-4 P4-S1 | SSO implementation |
| P7-S2 webhooks | PQP-6 IF IS3 | Auth enforcement |
| P7-S2 API | PQP-6 IF IS3, IS10 | Tenant isolation |

---

## Sign-off checklist

- [ ] Pen test scheduled and executed  
- [ ] Critical/high pen test findings remediated  
- [ ] OIDC security review complete  
- [ ] All API routes auth-tested  
- [ ] PQP-7 score ≥ 92/100  
