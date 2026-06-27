# PQP-3 Developer Experience — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **78/100**, certification **CONDITIONAL PASS**  
**Goal:** Close **100%** of V1 findings; golden path validated end-to-end; reach **≥ 90/100**.

**Duration:** 6 two-week sprints (12 weeks)  
**Team assumption:** 1 DevEx engineer + 1 frontend engineer (dashboard)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P3-G3-01 | V1 | `venruk info` and `config show` fail with path argument | P3-S0 | Open |
| P3-G3-02 | V1 | VS Code extension workflow not tested | P3-S1 | Open |
| P3-G3-03 | V1 | Developer survey (≥5 participants) not conducted | P3-S4 | Open |
| P3-G3-04 | V1 | Dashboard not validated in golden path | P3-S2 | Open |
| P3-G3-05 | V1 | IDE workflow not tested | P3-S1, P3-S3 | Open |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P3-E1 | CLI golden path fixes | P3-S0 |
| P3-E2 | VS Code e2e qualification | P3-S1 |
| P3-E3 | Dashboard developer golden path | P3-S2 |
| P3-E4 | JetBrains + MCP developer flows | P3-S3 |
| P3-E5 | Developer survey + friction assessment | P3-S4 |
| P3-E6 | PQP-3 re-qualification | P3-S5 |

---

## Sprint P3-S0 (Weeks 1–2) — CLI UX fixes

| Task | Deliverable | Finding |
|---|---|---|
| Fix `venruk info <path>` and `venruk config show <path>` | CLI patch | P3-G3-01 |
| Add CLI golden path integration test | `tests/integration/devex/` | P3-G3-01 |
| Update onboarding docs | docs | P3-G3-01 |

**Exit:** All PQP-3 CLI steps exit 0 with path argument.

---

## Sprint P3-S1 (Weeks 3–4) — VS Code golden path

| Task | Deliverable | Finding |
|---|---|---|
| Document VS Code install → scan → inline diagnostic flow | runbook | P3-G3-02, P3-G3-05 |
| Automated VS Code extension smoke (headless where possible) | test | P3-G3-02 |
| Fix blocking `spawnSync` if still present (cross-ref IR S8) | extension | P3-G3-02 |

**Exit:** VS Code workflow documented and tested.

---

## Sprint P3-S2 (Weeks 5–6) — Dashboard golden path

| Task | Deliverable | Finding |
|---|---|---|
| Developer journey: scan → dashboard → explain finding | e2e script | P3-G3-04 |
| Dashboard auth flow for developer persona | test with JWT | P3-G3-04 |
| Latency budget: dashboard actions < 3s on medium repo | perf note | P3-G3-04 |

**Exit:** Dashboard in golden path evidence bundle.

---

## Sprint P3-S3 (Weeks 7–8) — MCP + JetBrains developer flows

| Task | Deliverable | Finding |
|---|---|---|
| MCP golden path: explain, impact, policy evaluate | e2e tests | P3-G3-05 |
| JetBrains beta workflow (sync PQP-6 ES9) | plugin doc | P3-G3-05 |
| IDE parity matrix | `docs/devex/IDE_PARITY.md` | P3-G3-05 |

**Exit:** MCP qualified; JetBrains path documented (beta OK).

---

## Sprint P3-S4 (Weeks 9–10) — Developer survey

| Task | Deliverable | Finding |
|---|---|---|
| Recruit ≥ 5 internal/external developers | survey panel | P3-G3-03 |
| Friction assessment questionnaire (install, first scan, explain) | `evidence/survey-v2.json` | P3-G3-03 |
| NPS + top-3 friction items remediated or logged | decision log | P3-G3-03 |

**Exit:** Survey complete; NPS baseline recorded.

---

## Sprint P3-S5 (Weeks 11–12) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run full golden path | `evidence/v2/` |
| Update GAP_AUDIT + PQP3_CLEARANCE.md | sign-off |

**Target score:** ≥ 90/100

---

## Master plan sync

| PQP-3 | Sync with | Reason |
|---|---|---|
| P3-S1 VS Code | PQP-6 IR S8 | Extension hardening |
| P3-S3 JetBrains | PQP-6 ES9 | Plugin MVP |
| P3-S2 dashboard | PQP-6 IF IS3 | Auth required |
| P3-S4 survey | PQP-6 ES12 | POC playbook metrics |

---

## Sign-off checklist

- [ ] CLI path argument fixed  
- [ ] VS Code e2e green  
- [ ] Dashboard golden path evidence  
- [ ] MCP + IDE workflows tested  
- [ ] Developer survey (≥5) complete  
- [ ] PQP-3 score ≥ 90/100  
