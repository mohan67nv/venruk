# PQP-4 Enterprise Readiness — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **85/100**, certification **PASS** (upgraded after V1 remediation)  
**Goal:** Close remaining V1 gaps; reach **≥ 92/100**; satisfy release certification conditions.

**Duration:** 5 two-week sprints (10 weeks)  
**Team assumption:** 1 infra/SRE + 1 backend engineer

**Note:** V1 artifacts delivered (Docker, K8s, backup, JWT, RBAC). This plan closes **operational** and **identity** gaps.

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P4-G4-01 | V1 | SSO/OIDC federation not integrated (JWT bridge only) | P4-S1, P4-S2 | Open |
| P4-G4-02 | V1 | Live GitHub App install not tested in lab | P4-S3 | Open |
| P4-G4-03 | V1 | DR runbook not exercised live | P4-S0 | Open |

**Risk register cross-ref:** R-002 (mitigated), R-003, R-009

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P4-E1 | Disaster recovery live exercise | P4-S0 |
| P4-E2 | SSO/OIDC federation | P4-S1, P4-S2 |
| P4-E3 | GitHub App live lab | P4-S3 |
| P4-E4 | Enterprise readiness re-qualification | P4-S4 |

---

## Sprint P4-S0 (Weeks 1–2) — DR live exercise

| Task | Deliverable | Finding |
|---|---|---|
| Execute backup → restore on staging Postgres + filesystem store | DR report | P4-G4-03 |
| Document RTO/RPO achieved vs targets | runbook update | P4-G4-03 |
| Fix restore error swallowing (cross-ref IF IS9) | scripts | P4-G4-03 |

**Exit:** DR exercise passed; runbook validated.

---

## Sprint P4-S1 (Weeks 3–4) — OIDC integration design

| Task | Deliverable | Finding |
|---|---|---|
| OIDC provider integration (Okta/Azure AD test tenant) | config guide | P4-G4-01 |
| Map OIDC claims → Venruk RBAC roles | trust layer | P4-G4-01 |
| Security review of token validation path | PQP-7 cross-ref | P4-G4-01 |

**Exit:** OIDC login proven on staging dashboard.

---

## Sprint P4-S2 (Weeks 5–6) — SSO production hardening

| Task | Deliverable | Finding |
|---|---|---|
| Enforce SSO for Organization+ profile | deployment profile | P4-G4-01 |
| Session management + logout | API | P4-G4-01 |
| Sync with PQP-6 IF IS10 SaaS tenant persistence | cross-ref | P4-G4-01 |

**Exit:** SSO documented for enterprise buyers; staging enforced.

---

## Sprint P4-S3 (Weeks 7–8) — GitHub App live lab

| Task | Deliverable | Finding |
|---|---|---|
| Install GitHub App on test org | lab evidence | P4-G4-02 |
| Webhook delivery + rate limit behavior under 10-repo fleet | metrics | P4-G4-02 |
| Coordinate with PQP-1 P1-S3 live publish | shared token | P4-G4-02 |

**Exit:** Live GitHub App flow validated.

---

## Sprint P4-S4 (Weeks 9–10) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run enterprise readiness checklist | `evidence/v2/enterprise-readiness.json` |
| Update DORA proxy labeling (R-009) | product copy |
| PQP4_CLEARANCE.md | sign-off |

**Target score:** ≥ 92/100

---

## Master plan sync

| PQP-4 | Sync with | Reason |
|---|---|---|
| P4-S0 DR | PQP-6 IF IS9 | Backup/restore |
| P4-S1 SSO | PQP-6 IF IS10, ES10 | SaaS identity |
| P4-S3 GitHub | PQP-1 P1-S3 | Live publish |
| P4-S2 auth | PQP-6 IF IS3 | Dashboard auth |

---

## Sign-off checklist

- [ ] DR live exercise complete  
- [ ] OIDC/SSO integrated on staging  
- [ ] GitHub App live lab passed  
- [ ] DORA labeled as proxy metrics  
- [ ] PQP-4 score ≥ 92/100  
