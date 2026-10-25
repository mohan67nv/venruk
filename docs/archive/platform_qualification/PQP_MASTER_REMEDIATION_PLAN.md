# Venruk Platform — Master Remediation Plan (MRP)

**Status:** ACTIVE — binding execution plan  
**Version:** 1.0.0  
**Date:** 2026-06-27  
**Owner:** Platform Qualification Review Board  
**Baseline:** CONDITIONAL PASS — **83/100** ([PQP_RELEASE_CERTIFICATION.md](./PQP_RELEASE_CERTIFICATION.md))  
**Target:** **≥ 85/100** full PASS + Phase 6 implementation authorized

---

## Executive commitment

**Zero findings left open.** Every item listed in PQP-1 through PQP-10 gap audits and PQP-6 four-track remediation plans will be closed, verified, and re-qualified. No deferrals without explicit Review Board waiver logged in [PQP_DECISION_LOG.md](./PQP_DECISION_LOG.md).


| Commitment            | Metric                                                     |
| --------------------- | ---------------------------------------------------------- |
| Findings closed       | **182 / 182** (100%)                                       |
| PQP re-qualifications | **10 / 10**                                                |
| Release certification | CONDITIONAL → **PASS**                                     |
| Phase 6 kickoff       | Authorized at MRP-16 gate                                  |
| Calendar              | **32 weeks** (16 two-week master sprints, parallel tracks) |


**Strategic sequence (non-negotiable):**

1. **Scanner baseline depth** — native credibility first
2. **OSS integration hub** — compose, don't replace
3. **Platform seams** — orchestrator, WorkspaceService, jobs
4. **Infrastructure hardening** — auth, Postgres, observability
5. **Enterprise trust** — SaaS, SSO, pen test, pilot
6. **Master re-qualification** — all PQPs + scorecard update

---

## Source documents (all inputs merged)


| PQP       | Sprint plan                                                                                              |
| --------- | -------------------------------------------------------------------------------------------------------- |
| PQP-1     | [PQP1_REMEDIATION_SPRINT_PLAN.md](./PQP-1/PQP1_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-2     | [PQP2_REMEDIATION_SPRINT_PLAN.md](./PQP-2/PQP2_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-3     | [PQP3_REMEDIATION_SPRINT_PLAN.md](./PQP-3/PQP3_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-4     | [PQP4_REMEDIATION_SPRINT_PLAN.md](./PQP-4/PQP4_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-5     | [PQP5_REMEDIATION_SPRINT_PLAN.md](./PQP-5/PQP5_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-6 IR  | [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md) |
| PQP-6 AR  | [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md)     |
| PQP-6 IF  | [PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md) |
| PQP-6 ENT | [PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md)         |
| PQP-7     | [PQP7_REMEDIATION_SPRINT_PLAN.md](./PQP-7/PQP7_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-8     | [PQP8_REMEDIATION_SPRINT_PLAN.md](./PQP-8/PQP8_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-9     | [PQP9_REMEDIATION_SPRINT_PLAN.md](./PQP-9/PQP9_REMEDIATION_SPRINT_PLAN.md)                               |
| PQP-10    | [PQP10_REMEDIATION_SPRINT_PLAN.md](./PQP-10/PQP10_REMEDIATION_SPRINT_PLAN.md)                            |
| Index     | [PQP_REMEDIATION_MASTER_INDEX.md](./PQP_REMEDIATION_MASTER_INDEX.md)                                     |


---

## Team capacity model


| Track              | Role                   | FTE  | Owns epics                |
| ------------------ | ---------------------- | ---- | ------------------------- |
| **Scanner**        | Scanner engineers (×2) | 2.0  | MR-E01, MR-E02            |
| **Platform**       | Backend engineers (×2) | 2.0  | MR-E03–MR-E07, MR-E15     |
| **Architecture**   | Principal architect    | 0.5  | MR-E04, MR-E21            |
| **Infrastructure** | SRE / infra engineer   | 1.0  | MR-E05, MR-E13–MR-E17     |
| **DevEx**          | DevEx engineer         | 0.5  | MR-E10, MR-E20            |
| **Product/GTM**    | Product + CS           | 0.5  | MR-E18                    |
| **Security**       | Security engineer      | 0.5  | MR-E17 (pen test), MR-E05 |
| **Program**        | Qualification lead     | 0.25 | MR-E22                    |


**Total:** ~7.25 FTE — supports 6 parallel workstreams without serializing the 32-week calendar.

---

## Deduped master epics (22 epics — no duplicate work)


| Epic       | Name                                                        | Findings closed | Primary owner    | Wave |
| ---------- | ----------------------------------------------------------- | --------------- | ---------------- | ---- |
| **MR-E01** | Scanner baseline + OWASP benchmark + taint T1               | 12              | Scanner          | A    |
| **MR-E02** | OSS integration hub (`--with` + SARIF + catalog)            | 11              | Scanner          | A–B  |
| **MR-E03** | CI gate + verify prior RC1 fixes                            | 6               | Platform         | A    |
| **MR-E04** | Orchestrator hub + WorkspaceService seam                    | 14              | Platform + Arch  | A–B  |
| **MR-E05** | Dashboard auth, JWT/RBAC, webhooks, CORS                    | 12              | Infra + Platform | B    |
| **MR-E06** | Postgres store fix + schema unification + RLS               | 10              | Infra            | B    |
| **MR-E07** | Wave D correctness (DORA, devtools, HTTP, SBOM)             | 11              | Platform         | B    |
| **MR-E08** | Runtime bridge + workspace cache + perf baselines           | 10              | Platform + Infra | B–C  |
| **MR-E09** | Package hygiene + policy/governance ADR + import boundaries | 14              | Platform + Arch  | B    |
| **MR-E10** | IDE/MCP/CLI DevEx golden path                               | 13              | DevEx            | A–C  |
| **MR-E11** | Test completeness + scaffold honesty                        | 8               | Platform         | B–C  |
| **MR-E12** | Packaging cleanup (deps, dual frontend, cyclonedx)          | 6               | Platform         | C    |
| **MR-E13** | K8s/compose deploy hardening + FS locking                   | 14              | Infra            | B    |
| **MR-E14** | Observability (Prometheus, deep health, ready/live)         | 9               | Infra            | B–C  |
| **MR-E15** | Job queue + API async + rate limits + pagination            | 8               | Platform + Infra | C    |
| **MR-E16** | Backup/DR live + security hardening (IS12)                  | 10              | Infra            | C    |
| **MR-E17** | SaaS tenant + SSO/OIDC + LLM governance                     | 14              | Infra + Product  | C    |
| **MR-E18** | Enterprise GTM (pricing, SOC 2, pilot, POC kit)             | 12              | Product          | C–D  |
| **MR-E19** | Competitive lab (Sonar, CodeQL, Trivy, Snyk) + FP panel     | 8               | Scanner          | A–B  |
| **MR-E20** | Documentation + onboarding completeness                     | 4               | DevEx            | B–D  |
| **MR-E21** | Phase 6 architecture gates (7 gates + clearance)            | 18              | Architect        | B–D  |
| **MR-E22** | Master re-qualification + PASS certification                | All             | Program          | D    |


---

## Unified sprint calendar (16 master sprints × 2 weeks = 32 weeks)

Master sprint IDs: **MRP-01 … MRP-16**. Each cell lists parallel track work; all must complete before master sprint sign-off.

### Wave A — Foundation (MRP-01 → MRP-04, Weeks 1–8)


| Master sprint | Calendar | MR-E01 Scanner                  | MR-E02 OSS                | MR-E03 CI              | MR-E04 Orchestrator             | MR-E10 DevEx         | MR-E19 Competitive   | Other                        |
| ------------- | -------- | ------------------------------- | ------------------------- | ---------------------- | ------------------------------- | -------------------- | -------------------- | ---------------------------- |
| **MRP-01**    | W1–2     | ES0 ADRs, ES1 benchmark start   | —                         | IR S0 verify fixes     | AR AS0, P10-S0 ADR              | P3-S0 CLI fix        | P2-S0 lab bootstrap  | P1-S1 large-repo audit       |
| **MRP-02**    | W3–4     | ES1 OWASP pack, ES2 taint start | —                         | IR S1 `make check` CI  | AR AS1, P10-S1 WorkspaceService | P3-S1 VS Code        | P2-S1 matrix run     | P9-S0 onboarding start       |
| **MRP-03**    | W5–6     | ES2 taint T1, ES3 Java/Go start | ES4 runners design        | IR S2 orchestrator hub | AR AS2 jobs, P10-S2             | P3-S2 dashboard path | P2-S2 Semgrep parity | IF IS0 baseline              |
| **MRP-04**    | W7–8     | ES3 Java/Go beta                | ES4 `--with` runners ship | IR S2 plugin parity    | AR AS3 taxonomy                 | P3-S3 MCP flow       | P2-S3 FP protocol    | **GATE-A1** ES4 scanner gate |


**Wave A exit gate (GATE-A1):** Native recall ≥60% OR composed ≥80% on OWASP corpus; `make check` in CI; orchestrator hub merged.

---

### Wave B — Platform hardening (MRP-05 → MRP-08, Weeks 9–16)


| Master sprint | Calendar | MR-E05 Auth                       | MR-E06 Postgres       | MR-E07 Wave D       | MR-E09 Hygiene     | MR-E13 Deploy             | MR-E14 Obs           | MR-E19               | MR-E21             |
| ------------- | -------- | --------------------------------- | --------------------- | ------------------- | ------------------ | ------------------------- | -------------------- | -------------------- | ------------------ |
| **MRP-05**    | W9–10    | IF IS3 auth start, IR S3          | IF IS1 conn leak      | IR S4 DORA/devtools | AR AS4 governance  | IF IS2 FS lock            | —                    | P2-S4 SaaS eval      | AR AS5 services    |
| **MRP-06**    | W11–12   | IF IS3 webhooks, IR S3 CORS       | IF IS1 list_scans fix | IR S5 publish       | IR S7 packages     | IF IS4 K8s gaps           | IF IS6 metrics start | —                    | AR AS6 workspace   |
| **MRP-07**    | W13–14   | IR S4 complete                    | IF IS5 schema+RLS     | IR S6 runtime       | AR AS7 runtime ctx | IF IS4 dashboard in stack | IF IS6 deep health   | ES5 SARIF import     | AR AS8 store index |
| **MRP-08**    | W15–16   | **GATE-B1** auth enforced staging | IF IS5 StoreFactory   | IR S7 import-linter | AR AS9–AS11        | IF IS4 replicas=1 rule    | IF IS6 ready/live    | P2-S5 composed bench | P10-S3 fleet 1k    |


**Wave B exit gate (GATE-B1):** Dashboard authenticated; Postgres path works; ES5 SARIF import live; PQP-2 lab 6+ tools measured.

---

### Wave C — Enterprise readiness (MRP-09 → MRP-12, Weeks 17–24)


| Master sprint | Calendar | MR-E08 Perf                | MR-E15 Jobs         | MR-E16 DR/Sec     | MR-E17 SaaS        | MR-E18 GTM           | MR-E10           | MR-E20               |
| ------------- | -------- | -------------------------- | ------------------- | ----------------- | ------------------ | -------------------- | ---------------- | -------------------- |
| **MRP-09**    | W17–18   | IF IS7 cache, P5-S0 memory | IF IS8 async start  | IF IS9 backup     | —                  | ES7 governance docs  | P3-S4 survey     | P9-S1 doc hygiene    |
| **MRP-10**    | W19–20   | P5-S1 API latency          | P10-S2 job contract | P4-S0 DR exercise | IF IS10 SaaS start | ES8 benchmarks       | ES9 JetBrains    | ENT ES6 supply chain |
| **MRP-11**    | W21–22   | P5-S2 fleet 100            | IF IS8 rate limits  | IF IS9 CronJob    | ES10 SaaS+LLM gov  | ES11 trust/pricing   | IR S8 IDE/MCP    | P8-S2 pricing page   |
| **MRP-12**    | W23–24   | P5-S3 fleet 1000           | IR S9 tests         | IF IS12 security  | P4-S1 OIDC         | P7-S0 pen test scope | IR S10 packaging | P8-S3 pilot launch   |


**Wave C exit gate (GATE-C1):** SaaS POC env live; SSO on staging; pen test scheduled; design partner pilot active; infra ≥75/100.

---

### Wave D — Sign-off (MRP-13 → MRP-16, Weeks 25–32)


| Master sprint | Calendar | MR-E18 Pilot                      | MR-E21 Phase 6         | MR-E22 Re-qual       | Track completions              |
| ------------- | -------- | --------------------------------- | ---------------------- | -------------------- | ------------------------------ |
| **MRP-13**    | W25–26   | P8-S4 pilot metrics, ES12 POC kit | P10-S4 gates verify    | —                    | P4-S2 SSO, P7-S1 pen test exec |
| **MRP-14**    | W27–28   | ES11 SOC 2 progress, case study   | AR AS12 clearance      | PQP 1–5 re-run       | P1–P5 clearance docs           |
| **MRP-15**    | W29–30   | P8-S5 product re-qual             | P10-S5 arch re-qual    | PQP 7–10 re-run      | IR/AR/IF/ENT sign-off          |
| **MRP-16**    | W31–32   | **GATE-D1** full PASS             | **GATE-D2** Phase 6 GO | Master scorecard ≥85 | PQP_RELEASE update             |


**Wave D exit gates:**

- **GATE-D1 (Full PASS):** Weighted score ≥85; all 182 findings ✅; release certification PASS  
- **GATE-D2 (Phase 6 GO):** `PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md` + 7 architecture gates green

---

## Go / no-go gates (binding)


| Gate        | When       | Criteria (all required)                                               | Blocks                    |
| ----------- | ---------- | --------------------------------------------------------------------- | ------------------------- |
| **GATE-A1** | End MRP-04 | ES4 scanner gate; CI `make check`; IR S2 orchestrator merged          | Enterprise GTM, POC sales |
| **GATE-B1** | End MRP-08 | Dashboard auth; Postgres store; competitive lab 6 tools; SARIF import | SaaS GA, pilot contracts  |
| **GATE-C1** | End MRP-12 | SaaS POC; SSO staging; pen test booked; pilot LOI; infra ≥75          | MSA conversations         |
| **GATE-D1** | End MRP-16 | Score ≥85; 182/182 findings closed; 10 PQP clearances                 | Public GA claim           |
| **GATE-D2** | End MRP-16 | 7 Phase 6 arch gates; WorkspaceService live; observability deployed   | Phase 6 feature coding    |


**Release certification conditions** ([PQP_RELEASE_CERTIFICATION.md](./PQP_RELEASE_CERTIFICATION.md)) mapped:


| Condition                   | Closed by gate                |
| --------------------------- | ----------------------------- |
| 1. Competitive lab complete | GATE-B1 (MRP-08)              |
| 2. Live enterprise pilot    | GATE-C1 → GATE-D1 (MRP-12–16) |
| 3. WorkspaceService seam    | GATE-B1 (MRP-08)              |
| 4. Observability stack      | GATE-C1 (MRP-12)              |


---

## Complete finding traceability ledger

**Status key:** 🔴 Open → 🟡 In progress → 🟢 Done at gate  
**Every row must reach 🟢 before MRP-16.**

### PQP-1 Repository Validation (4 findings → MR-E01, MR-E04)


| ID       | Finding                        | Epic   | Master sprint | Owner    | Gate | Status |
| -------- | ------------------------------ | ------ | ------------- | -------- | ---- | ------ |
| P1-G1-01 | Large repo 0 findings          | MR-E01 | MRP-01–02     | Scanner  | A1   | 🔴     |
| P1-G1-02 | Live GitHub publish not tested | MR-E18 | MRP-11        | Platform | C1   | 🔴     |
| P1-G1-03 | Fleet 10 not 100               | MR-E08 | MRP-10        | Infra    | C1   | 🔴     |
| P1-G1-04 | Synthetic fixtures only        | MR-E01 | MRP-02        | Scanner  | A1   | 🔴     |


### PQP-2 Competitive Benchmark (4 findings → MR-E19, MR-E02)


| ID       | Finding                      | Epic   | Master sprint | Owner   | Gate | Status |
| -------- | ---------------------------- | ------ | ------------- | ------- | ---- | ------ |
| P2-G2-01 | 6/7 competitors not runnable | MR-E19 | MRP-01–06     | Scanner | B1   | 🔴     |
| P2-G2-02 | Semgrep auto 0 vs Venruk 2   | MR-E19 | MRP-04        | Scanner | A1   | 🔴     |
| P2-G2-03 | No FP sampling               | MR-E19 | MRP-07        | Scanner | B1   | 🔴     |
| P2-G2-04 | SaaS competitors blocked     | MR-E19 | MRP-05        | Product | B1   | 🔴     |


### PQP-3 Developer Experience (5 findings → MR-E10)


| ID       | Finding                      | Epic   | Master sprint | Owner | Gate | Status |
| -------- | ---------------------------- | ------ | ------------- | ----- | ---- | ------ |
| P3-G3-01 | CLI info/config path fail    | MR-E10 | MRP-01        | DevEx | A1   | 🔴     |
| P3-G3-02 | VS Code not tested           | MR-E10 | MRP-02        | DevEx | A1   | 🔴     |
| P3-G3-03 | No developer survey          | MR-E10 | MRP-09        | DevEx | C1   | 🔴     |
| P3-G3-04 | Dashboard not in golden path | MR-E10 | MRP-03        | DevEx | B1   | 🔴     |
| P3-G3-05 | IDE workflow not tested      | MR-E10 | MRP-03–11     | DevEx | C1   | 🔴     |


### PQP-4 Enterprise Readiness (3 findings → MR-E16, MR-E17)


| ID       | Finding                    | Epic   | Master sprint | Owner    | Gate | Status |
| -------- | -------------------------- | ------ | ------------- | -------- | ---- | ------ |
| P4-G4-01 | SSO/OIDC not integrated    | MR-E17 | MRP-11–13     | Infra    | C1   | 🔴     |
| P4-G4-02 | Live GitHub App not tested | MR-E18 | MRP-11        | Platform | C1   | 🔴     |
| P4-G4-03 | DR runbook not exercised   | MR-E16 | MRP-10        | Infra    | C1   | 🔴     |


### PQP-5 Performance (3 findings → MR-E08)


| ID       | Finding                       | Epic   | Master sprint | Owner    | Gate | Status |
| -------- | ----------------------------- | ------ | ------------- | -------- | ---- | ------ |
| P5-G5-01 | Memory RSS not measured       | MR-E08 | MRP-09        | Platform | C1   | 🔴     |
| P5-G5-02 | API latency not measured      | MR-E08 | MRP-10        | Infra    | C1   | 🔴     |
| P5-G5-03 | 100/1000 fleet simulated only | MR-E08 | MRP-10–11     | Infra    | C1   | 🔴     |


### PQP-7 Security (2 findings → MR-E17, MR-E05)


| ID       | Finding                | Epic   | Master sprint | Owner    | Gate | Status |
| -------- | ---------------------- | ------ | ------------- | -------- | ---- | ------ |
| P7-G7-01 | Pen test not scheduled | MR-E17 | MRP-11–13     | Security | D1   | 🔴     |
| P7-G7-02 | OIDC not integrated    | MR-E17 | MRP-11–13     | Security | C1   | 🔴     |


### PQP-8 Product (2 findings → MR-E18)


| ID       | Finding                | Epic   | Master sprint | Owner   | Gate | Status |
| -------- | ---------------------- | ------ | ------------- | ------- | ---- | ------ |
| P8-G8-01 | CTO 72 — POC not GA    | MR-E18 | MRP-12–15     | Product | D1   | 🔴     |
| P8-G8-02 | No live customer pilot | MR-E18 | MRP-12–14     | Product | D1   | 🔴     |


### PQP-9 Documentation (2 findings → MR-E20)


| ID       | Finding                   | Epic   | Master sprint | Owner | Gate | Status |
| -------- | ------------------------- | ------ | ------------- | ----- | ---- | ------ |
| P9-G9-01 | VS Code not in onboarding | MR-E20 | MRP-02–09     | DevEx | B1   | 🔴     |
| P9-G9-02 | Doc typos (stracture.md)  | MR-E20 | MRP-09        | DevEx | C1   | 🔴     |


### PQP-10 Future Architecture (2 + 4 Phase 6 → MR-E04, MR-E15, MR-E21)


| ID         | Finding                          | Epic   | Master sprint | Owner     | Gate | Status |
| ---------- | -------------------------------- | ------ | ------------- | --------- | ---- | ------ |
| P10-G10-01 | WorkspaceService not implemented | MR-E04 | MRP-02–03     | Architect | B1   | 🔴     |
| P10-G10-02 | 1000-repo not live-tested        | MR-E08 | MRP-08–11     | Infra     | C1   | 🔴     |
| DR-P6-001  | WorkspaceService seam            | MR-E04 | MRP-02–03     | Architect | B1   | 🔴     |
| DR-P6-002  | Job orchestration                | MR-E15 | MRP-03–10     | Platform  | C1   | 🔴     |
| CAP-P6-001 | Multi-tenant isolation           | MR-E06 | MRP-07        | Infra     | C1   | 🔴     |
| CAP-P6-002 | Observability stack              | MR-E14 | MRP-06–12     | Infra     | C1   | 🔴     |


### PQP-6 Implementation (38 findings → MR-E03–MR-E12)


| ID                                                     | Class  | Epic   | Master sprint | Status    |
| ------------------------------------------------------ | ------ | ------ | ------------- | --------- |
| R-B-RC1-1                                              | RC1    | MR-E03 | MRP-01        | 🔴 verify |
| R-B-RC1-2                                              | RC1    | MR-E03 | MRP-01        | 🔴 verify |
| R-B-V1-8                                               | V1     | MR-E03 | MRP-01        | 🔴 verify |
| R-A-RC1-3, R-B-V1-6                                    | RC1    | MR-E03 | MRP-02        | 🔴        |
| R-A-RC1-1, R-A-RC1-2, R-A-V1-1, R-A-V1-3, R-B-XT-4     | RC1/V1 | MR-E04 | MRP-03        | 🔴        |
| R-A-V1-2, R-B-V1-5, R-B-L-4                            | V1     | MR-E05 | MRP-05–06     | 🔴        |
| R-B-V1-1…4, R-B-V1.1-2…4, R-B-L-5                      | V1     | MR-E07 | MRP-05–07     | 🔴        |
| R-B-V1-3, R-A-L-5, R-B-XT-3                            | V1     | MR-E07 | MRP-07        | 🔴        |
| R-B-V1.1-5, R-B-L-1                                    | V1.1   | MR-E08 | MRP-07        | 🔴        |
| R-B-V1-7, R-A-V1.1-1/2, R-B-V1.1-7, R-B-XT-2, R-A-V1-4 | V1     | MR-E09 | MRP-07–08     | 🔴        |
| R-B-V1.1-1, R-B-V1.1-6, R-B-XT-1                       | V1.1   | MR-E10 | MRP-11        | 🔴        |
| R-A-V1.1-3/4, R-B-L-2/3, R-B-XT-3                      | V1.1   | MR-E11 | MRP-12        | 🔴        |
| R-A-L-1…4                                              | Low    | MR-E12 | MRP-12        | 🔴        |


### PQP-6 Infrastructure (42 findings → MR-E05–MR-E17)


| ID                                 | Class   | Epic   | Master sprint | Status    |
| ---------------------------------- | ------- | ------ | ------------- | --------- |
| IF-X-1, IF-X-2, IF-X-3             | Stale   | MR-E13 | MRP-03        | 🔴 verify |
| IF-CR-1, IF-MJ-2, IF-MJ-3          | RC1/V1  | MR-E06 | MRP-05–06     | 🔴        |
| IF-CR-2, IF-SG-2                   | RC1     | MR-E13 | MRP-05        | 🔴        |
| IF-CR-3, IF-MJ-5, IF-V1-10, IF-L-3 | RC1/V1  | MR-E05 | MRP-05–06     | 🔴        |
| IF-CR-4, IF-V1-1/8/9, IF-L-5/7     | RC1/V1  | MR-E13 | MRP-06        | 🔴        |
| IF-CR-5, IF-CR-6, IF-SG-4          | RC1     | MR-E06 | MRP-07        | 🔴        |
| IF-V1-2, IF-V1-4, IF-SG-1, IF-L-8  | V1      | MR-E14 | MRP-06–10     | 🔴        |
| IF-MJ-1, IF-MJ-6, IF-SG-3          | V1      | MR-E08 | MRP-09        | 🔴        |
| IF-V1-3, IF-V1-7, IF-L-4           | V1      | MR-E15 | MRP-10–11     | 🔴        |
| IF-V1-5, IF-SG-6                   | V1      | MR-E16 | MRP-10–11     | 🔴        |
| IF-CR-7, IF-L-1                    | RC1/Low | MR-E17 | MRP-11–12     | 🔴        |
| IF-MJ-4, IF-L-9                    | V1/Low  | MR-E08 | MRP-11        | 🔴        |
| IF-V1-6, IF-SG-5, IF-L-2/6         | V1/Low  | MR-E16 | MRP-12        | 🔴        |


### PQP-6 Architecture (40 findings → MR-E04, MR-E09, MR-E21)


| ID                                              | Class     | Epic   | Master sprint | Status |
| ----------------------------------------------- | --------- | ------ | ------------- | ------ |
| AR-V1-6, AR-P6-G7                               | V1/Gate   | MR-E21 | MRP-01        | 🔴     |
| AR-RC1-1, AR-L-1                                | RC1       | MR-E04 | MRP-03        | 🔴     |
| AR-RC1-2, AR-P6-G1                              | RC1/Gate  | MR-E15 | MRP-03–10     | 🔴     |
| AR-RC1-3, AR-P6-G2                              | RC1/Gate  | MR-E21 | MRP-03        | 🔴     |
| AR-V1-1, AR-P6-G2 partial                       | V1        | MR-E09 | MRP-07        | 🔴     |
| AR-V1-2, AR-P6-G3                               | V1/Gate   | MR-E21 | MRP-05        | 🔴     |
| AR-V1-3, AR-G1-1                                | V1        | MR-E21 | MRP-06        | 🔴     |
| AR-V1-4, AR-P6-G6                               | V1/Gate   | MR-E08 | MRP-07        | 🔴     |
| AR-V1-5, AR-G2-1, AR-L-2, AR-P6-G4              | V1/Gate   | MR-E21 | MRP-07–08     | 🔴     |
| AR-V1-7/8, AR-V1.1-3/6/7/8, AR-L-4/5            | V1        | MR-E04 | MRP-05–08     | 🔴     |
| AR-V1.1-4/9, AR-PI-1                            | V1.1      | MR-E21 | MRP-08        | 🔴     |
| AR-V1.1-1/2/5/10/11, AR-G4-1, AR-G5-1, AR-P6-G5 | V1.1/Gate | MR-E11 | MRP-12–15     | 🔴     |
| AR-V1-9, AR-L-3, AR-MA-1                        | V1/Low    | MR-E09 | MRP-08–15     | 🔴     |
| AR-P6-G1…G7 all                                 | Gate      | MR-E21 | MRP-15–16     | 🔴     |


### PQP-6 Enterprise (35 findings → MR-E01, MR-E02, MR-E17, MR-E18)


| ID                                         | Class     | Epic      | Master sprint | Status                  |
| ------------------------------------------ | --------- | --------- | ------------- | ----------------------- |
| ENT-ST-1, ENT-ST-2, ENT-SG-1               | Strategic | MR-E01/02 | MRP-01        | 🔴                      |
| ENT-SC-1, ENT-SC-2                         | V1        | MR-E01    | MRP-01–02     | 🔴                      |
| ENT-SC-3                                   | V1        | MR-E01    | MRP-03        | 🔴                      |
| ENT-CR-3, ENT-CR-4                         | RC1       | MR-E01    | MRP-01–04     | 🔴                      |
| ENT-CR-5, ENT-SC-4, ENT-L-3                | RC1/V1    | MR-E02    | MRP-04–07     | 🔴                      |
| ENT-MJ-4                                   | V1        | MR-E02    | MRP-07        | 🔴                      |
| ENT-SC-6                                   | V1        | MR-E02    | MRP-10        | 🔴                      |
| ENT-L-2                                    | Low       | MR-E18    | MRP-09        | 🔴                      |
| ENT-SC-5, ENT-SG-3, ENT-MJ-3               | V1        | MR-E19    | MRP-10        | 🔴                      |
| ENT-CR-6                                   | RC1       | MR-E10    | MRP-11        | 🔴                      |
| ENT-CR-1, ENT-CR-7, ENT-MJ-1/2/7, ENT-SG-5 | RC1/V1    | MR-E17    | MRP-11–12     | 🔴                      |
| ENT-CR-2, ENT-CR-8, ENT-CR-9, ENT-SG-4/6   | RC1/V1    | MR-E18    | MRP-11–14     | 🔴                      |
| ENT-CR-10, ENT-MJ-5/6, ENT-SG-2            | RC1/V1    | MR-E18    | MRP-13        | 🔴                      |
| ENT-L-1                                    | Low       | —         | —             | 🟢 Superseded (IF plan) |


**Finding totals:** 182 tracked | 181 to close | 1 superseded (ENT-L-1)

---

## Master sprint dependency graph

```mermaid
flowchart TB
    M01[MRP-01 Foundation]
    M04[MRP-04 GATE-A1 Scanner]
    M08[MRP-08 GATE-B1 Platform]
    M12[MRP-12 GATE-C1 Enterprise]
    M16[MRP-16 GATE-D1 PASS + Phase6 GO]

    M01 --> M04
    M04 --> M08
    M08 --> M12
    M12 --> M16

    subgraph waveA [Wave A]
        M01
        M02[MRP-02]
        M03[MRP-03]
        M04
    end

    subgraph waveB [Wave B]
        M05[MRP-05]
        M08
    end

    subgraph waveC [Wave C]
        M09[MRP-09]
        M12
    end

    subgraph waveD [Wave D]
        M13[MRP-13]
        M16
    end

    M02 --> M03 --> M04
    M04 --> M05
    M05 --> M08
    M08 --> M09
    M09 --> M12
    M12 --> M13
    M13 --> M16
```



---

## Score targets by PQP (must all hit before GATE-D1)


| PQP                  | Baseline | Target  | Clearance doc                         |
| -------------------- | -------- | ------- | ------------------------------------- |
| PQP-1                | 92       | **95**  | PQP1_CLEARANCE.md                     |
| PQP-2                | 65       | **85**  | PQP2_CLEARANCE.md                     |
| PQP-3                | 78       | **90**  | PQP3_CLEARANCE.md                     |
| PQP-4                | 85       | **92**  | PQP4_CLEARANCE.md                     |
| PQP-5                | 88       | **92**  | PQP5_CLEARANCE.md                     |
| PQP-6 Implementation | 78       | **90**  | PQP6_IMPLEMENTATION_CLEARANCE.md      |
| PQP-6 Architecture   | 82       | **92**  | PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md |
| PQP-6 Infrastructure | 42–87    | **85**  | PQP6_INFRASTRUCTURE_CLEARANCE.md      |
| PQP-6 Enterprise     | 68–72    | **85**  | PQP6_ENTERPRISE_CLEARANCE.md          |
| PQP-7                | 85       | **92**  | PQP7_CLEARANCE.md                     |
| PQP-8                | 75       | **85**  | PQP8_CLEARANCE.md                     |
| PQP-9                | 88       | **95**  | PQP9_CLEARANCE.md                     |
| PQP-10               | 80       | **90**  | PQP10_CLEARANCE.md                    |
| **Weighted overall** | **83**   | **≥85** | PQP_RELEASE_CERTIFICATION v2          |


---

## Process gates (every master sprint)

1. **Finding closure** — all findings mapped to this sprint → 🟢 or waived in DECISION_LOG
2. `**make check` green** — no regression
3. **Staging smoke** — compose/minikube where infra touched
4. **Benchmark delta** — scanner/perf numbers published when epic MR-E01/E08 touched
5. **Reject-first re-audit** — sprint scope reviewed before sign-off
6. **No score inflation** — re-qualification only with evidence bundles

---

## MRP-16 final sign-off checklist (182/182)

### Scanner & competitive (MR-E01, MR-E02, MR-E19) — 31 items

- [ ] ES4 scanner baseline gate green  
- [ ] OWASP benchmark CI on every PR  
- [ ] Taint T1 live for Python  
- [ ] Java + Go beta scanning  
- [ ] `--with trivy,semgrep,gitleaks` shipped  
- [ ] SARIF import (CodeQL, Sonar) documented  
- [ ] Integration Catalog 6+ tools  
- [ ] Competitive matrix v2 (6+ tools)  
- [ ] FP sampling report  
- [ ] P1-G1-01…04 closed  
- [ ] P2-G2-01…04 closed  
- [ ] ENT-SC-1…6, ENT-CR-3…5 closed  

### Platform & architecture (MR-E03–MR-E09, MR-E21) — 52 items

- [ ] All 38 IR findings closed  
- [ ] All 40 AR findings closed  
- [ ] 7 Phase 6 architecture gates green  
- [ ] WorkspaceService sole entry point  
- [ ] Job orchestration contract live  
- [ ] Policy/governance ADR merged  
- [ ] Import-linter in CI  
- [ ] P10-G10-01…02, DR-P6-001/002 closed  

### Infrastructure (MR-E05, MR-E06, MR-E13–MR-E17) — 42 items

- [ ] All IF findings closed (41 + 3 verify)  
- [ ] Postgres pooled engine; list_scans works  
- [ ] Dashboard + webhooks authenticated  
- [ ] Prometheus + deep health + ready/live  
- [ ] Backup CronJob + restore test  
- [ ] SaaS tenant persisted  
- [ ] OIDC/JWKS path  
- [ ] Infra score ≥85  

### DevEx & docs (MR-E10, MR-E20) — 9 items

- [ ] P3-G3-01…05 closed  
- [ ] P9-G9-01…02 closed  
- [ ] CLI + VS Code + MCP + JetBrains beta golden paths  

### Enterprise & product (MR-E18) — 14 items

- [ ] All ENT-CR/MJ/SG (except ENT-L-1) closed  
- [ ] P8-G8-01…02 closed  
- [ ] Pricing + trust center live  
- [ ] Pen test complete  
- [ ] ≥1 design partner pilot with metrics  
- [ ] POC playbook published  

### Performance & security (MR-E08, MR-E16, MR-E17) — 8 items

- [ ] P5-G5-01…03 closed  
- [ ] P7-G7-01…02 closed  
- [ ] P4-G4-01…03 closed  
- [ ] 100 + 1000 repo fleet measured  

### Program (MR-E22) — 4 items

- [ ] 10/10 PQP clearance documents issued  
- [ ] PQP_SCORECARD updated ≥85  
- [ ] PQP_RELEASE_CERTIFICATION v2 = PASS  
- [ ] Phase 6 implementation kickoff authorized  

---

## Risk register closure (all R-001…R-010)


| Risk ID                   | Mitigation sprint  | Status |
| ------------------------- | ------------------ | ------ |
| R-001 Large repo SLA      | MRP-10 (P5)        | 🔴     |
| R-002 Enterprise deploy   | MRP-05–12 (IF)     | 🔴     |
| R-003 GitHub rate limits  | MRP-11 (P4)        | 🔴     |
| R-004 Unauthenticated API | MRP-05 (IF IS3)    | 🔴     |
| R-005 Doc drift           | MRP-09 (P9)        | 🔴     |
| R-006 IDE immaturity      | MRP-11 (ES9/IR S8) | 🔴     |
| R-007 Unfair benchmark    | MRP-01–06 (P2)     | 🔴     |
| R-008 Draft reviews       | MRP-16 re-qual     | 🔴     |
| R-009 DORA proxy          | MRP-07 (IR S4)     | 🔴     |
| R-010 1000-repo fleet     | MRP-11 (P5/P10)    | 🔴     |


---

## Deliverables at MRP-16


| Deliverable                          | Path                                                 |
| ------------------------------------ | ---------------------------------------------------- |
| Master remediation completion report | `PQP_MASTER_REMEDIATION_COMPLETION_REPORT.md`        |
| Updated scorecard                    | `PQP_SCORECARD.md`                                   |
| Release certification v2             | `PQP_RELEASE_CERTIFICATION.md`                       |
| Phase 6 kickoff authorization        | `PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md`        |
| Finding ledger (all 🟢)              | This document § Complete finding traceability ledger |


---

*Master Remediation Plan v1.0.0 — 182 findings — 32 weeks — zero untouched — COMMITTED TO FINISH*