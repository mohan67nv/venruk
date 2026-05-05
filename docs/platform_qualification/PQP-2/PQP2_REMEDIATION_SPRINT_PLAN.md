# PQP-2 Competitive Benchmark — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **65/100**, certification **CONDITIONAL PASS**  
**Goal:** Complete full competitive matrix; close **100%** of V1 findings; reach **≥ 85/100**.

**Duration:** 6 two-week sprints (12 weeks)  
**Team assumption:** 1 platform engineer + 1 scanner engineer

**Strategic alignment:** Scanner baseline + OSS compose layer — [PQP6_ENTERPRISE ES4–ES5](../PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P2-G2-01 | V1 | 6 of 7 competitors not runnable in qual environment | P2-S0, P2-S1 | Open |
| P2-G2-02 | Low | Semgrep auto 0 findings vs Venruk 2 on medium fixture | P2-S2 | Open |
| P2-G2-03 | V1 | No manual FP sampling (human review panel) | P2-S3 | Open |
| P2-G2-04 | V1 | CodeRabbit/Sourcegraph require SaaS credentials | P2-S4 | Open |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P2-E1 | Qualification lab (Sonar, CodeQL, Trivy, Snyk) | P2-S0, P2-S1 |
| P2-E2 | Full matrix on PQP-1 fixtures | P2-S1, P2-S2 |
| P2-E3 | FP sampling + honest comparison report | P2-S3 |
| P2-E4 | SaaS competitor evaluation | P2-S4 |
| P2-E5 | Composed-mode benchmarks | P2-S5 |
| P2-E6 | PQP-2 re-qualification | P2-S5 |

---

## Sprint P2-S0 (Weeks 1–2) — Qualification lab bootstrap

| Task | Deliverable | Finding |
|---|---|---|
| Document tool versions in `qualification-lab/` compose or scripts | lab manifest | P2-G2-01 |
| Install SonarQube scanner, CodeQL CLI, Trivy, Snyk CLI | lab setup doc | P2-G2-01 |
| Pin same repo SHA as PQP-1 medium fixture | reproducibility doc | P2-G2-01 |

**Exit:** All 4 blocked tools runnable locally or in CI.

---

## Sprint P2-S1 (Weeks 3–4) — Full matrix execution

| Task | Deliverable | Finding |
|---|---|---|
| Run Venruk, Semgrep, Sonar, CodeQL, Trivy, Snyk on medium-python-app | `evidence/v2/` | P2-G2-01 |
| Run same on large-python-app | evidence | P2-G2-01 |
| Update [PQP_COMPETITIVE_MATRIX.md](../PQP_COMPETITIVE_MATRIX.md) | matrix v2 | P2-G2-01 |

**Exit:** 6+ tools measured on ≥ 2 fixtures.

---

## Sprint P2-S2 (Weeks 5–6) — Semgrep rule-set parity analysis

| Task | Deliverable | Finding |
|---|---|---|
| Re-run Semgrep with explicit rule packs (not auto-only) | semgrep evidence | P2-G2-02 |
| Document why auto=0 vs Venruk=2 | analysis doc | P2-G2-02 |
| Run Venruk `--with semgrep` composed mode | cross-ref ES4 | P2-G2-02 |

**Exit:** Composed vs native vs Semgrep-only table published.

---

## Sprint P2-S3 (Weeks 7–8) — False-positive sampling

| Task | Deliverable | Finding |
|---|---|---|
| Define FP review panel process (≥ 3 reviewers) | FP protocol | P2-G2-03 |
| Sample 50 findings across tools on shared corpus | FP report | P2-G2-03 |
| Precision/recall table per tool | benchmark doc | P2-G2-03 |

**Exit:** FP sampling complete; precision documented.

---

## Sprint P2-S4 (Weeks 9–10) — SaaS competitors

| Task | Deliverable | Finding |
|---|---|---|
| Sourcegraph/Cody evaluation (if credentials) OR documented block | evidence | P2-G2-04 |
| CodeRabbit evaluation OR defer with decision log | PQP_DECISION_LOG | P2-G2-04 |
| Positioning: Venruk composes with Sourcegraph | sales doc | P2-G2-04 |

**Exit:** SaaS tools evaluated or formally deferred.

---

## Sprint P2-S5 (Weeks 11–12) — Composed benchmarks + sign-off

| Task | Deliverable | Finding |
|---|---|---|
| Venruk native vs composed vs best-single-tool TCO story | `docs/enterprise/benchmarks/COMPETITIVE_V2.md` | All |
| Re-run `pqp_runner.py pqp2` | PQP2_CLEARANCE.md | All |
| Release certification condition #1 satisfied | PQP_RELEASE update | All |

**Target score:** ≥ 85/100

---

## Master plan sync

| PQP-2 | Sync with | Reason |
|---|---|---|
| P2-S2 composed | PQP-6 ES4 | `--with` runners |
| P2-S1 lab | PQP-6 ES5 | SARIF ingest |
| P2-S3 FP | PQP-6 ES1 | Scanner benchmark CI |

---

## Sign-off checklist

- [ ] SonarQube, CodeQL, Trivy, Snyk measured  
- [ ] FP sampling report published  
- [ ] Competitive matrix v2 complete  
- [ ] Composed-mode benchmarks documented  
- [ ] PQP-2 score ≥ 85/100  
