# PQP-1 Repository Validation — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **92/100**, certification **PASS**  
**Goal:** Close **100%** of V1/Low findings; reach **≥ 95/100** on re-qualification.

**Duration:** 4 two-week sprints (8 weeks)  
**Team assumption:** 1 scanner engineer + 1 platform engineer

**Companion plans:** [PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md](../PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md) (ES1–ES3 scanner depth)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P1-G1-01 | V1 | Large fixture (500 files) returned 0 findings despite seeded patterns | P1-S1, P1-S2 | Open |
| P1-G1-02 | V1 | GitHub publish validated via unit test only; no live token | P1-S3 | Open |
| P1-G1-03 | Low | Fleet limited to 10 repos in PQP-1 scope | P1-S4 | Open |
| P1-G1-04 | Low | Fixtures are synthetic Python only | P1-S2 | Open |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P1-E1 | Large-repo detection coverage | P1-S1, P1-S2 |
| P1-E2 | Live GitHub publish smoke | P1-S3 |
| P1-E3 | Fleet scale re-validation | P1-S4 |
| P1-E4 | PQP-1 re-qualification | P1-S4 |

---

## Sprint P1-S1 (Weeks 1–2) — Large-repo rule tuning

| Task | Deliverable | Finding |
|---|---|---|
| Audit large-python-app seeded vulns vs rule hits | gap report | P1-G1-01 |
| Extend SAST/secrets patterns for `os.environ`, config injection at scale | rule pack | P1-G1-01 |
| Add PQP-1 regression: large fixture must find ≥ N seeded issues | `tests/integration/pqp1/` | P1-G1-01 |

**Exit:** Large fixture finds all seeded critical/high patterns.

---

## Sprint P1-S2 (Weeks 3–4) — Fixture expansion

| Task | Deliverable | Finding |
|---|---|---|
| Add one OSS mirror fixture (FastAPI or similar subset) | `fixtures/oss-mirror/` | P1-G1-04 |
| Re-run pipeline on OSS mirror; document delta vs synthetic | evidence | P1-G1-04 |
| Cross-ref scanner benchmark from PQP-6 ES1 | link | P1-G1-01 |

**Exit:** ≥ 2 fixture types validated (synthetic + OSS subset).

---

## Sprint P1-S3 (Weeks 5–6) — Live GitHub publish

| Task | Deliverable | Finding |
|---|---|---|
| Sandbox GitHub App token in CI (optional secret) | workflow | P1-G1-02 |
| Live publish smoke on test repo | `evidence/github-publish/live/` | P1-G1-02 |
| Document fallback when token absent | EXECUTION.md update | P1-G1-02 |

**Exit:** Live publish proven OR documented accepted waiver with security sign-off.

---

## Sprint P1-S4 (Weeks 7–8) — Fleet re-validation + sign-off

| Task | Deliverable | Finding |
|---|---|---|
| Re-run 10-repo fleet with updated rules | `evidence/multi-repo/v2/` | P1-G1-03 |
| Coordinate 100-repo spot check with PQP-5 P5-S2 | cross-ref | P1-G1-03 |
| Re-run `pqp_runner.py pqp1`; update GAP_AUDIT | PQP1_CLEARANCE.md | All |

**Target score:** ≥ 95/100

---

## Master plan sync

| PQP-1 | Depends on | Reason |
|---|---|---|
| P1-S1 rules | PQP-6 ES1 | Shared OWASP benchmark |
| P1-S4 fleet | PQP-5 P5-S2 | 100-repo validation |
| P1-S3 GitHub | PQP-4 P4-S2 | Live App lab |

---

## Sign-off checklist

- [ ] Large fixture detection gap closed  
- [ ] OSS mirror fixture added  
- [ ] Live GitHub publish tested or waived  
- [ ] Fleet evidence updated  
- [ ] PQP-1 score ≥ 95/100  
