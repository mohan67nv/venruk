# Phase 6 Sprint Plan — Full-Stack Parity Layers 4–6 + Procurement Complete

**Status:** Planning document (no implementation)  
**Duration:** 36 weeks (18 two-week sprints)  
**Score target:** 93–95 → **95–98/100**  
**Goal:** F500 procurement-complete  

**References:**
- [PLATFORM_ROADMAP.md](../00-platform/PLATFORM_ROADMAP.md) — Phase 6 (Months 28–36)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)
- [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md)

**Team assumption:** 10–14 engineers + compliance lead + ops

**Process gate (every sprint):** Reject-first gap audit against frozen blueprint → numbered omission list → implement RC1 only → re-audit until zero before sprint sign-off.

---

## Pre-Phase 6 entry gates

| Gate | Required evidence |
|---|---|
| Phase 5 RC certified | `PHASE5_RC_CERTIFICATION_REPORT.md` PASS |
| SOC 2 observation started | Auditor engaged Phase 4; ≥3 months observation |
| Pen test remediated | No Critical open |
| 3 design partners active | F500 pilot track (GTM, not code) |

---

## Epic map

| Epic ID | Name | Layer | Owner | Est. sprints |
|---|---|---:|---|---:|
| **P6-E1** | Operational scale (2000 repos, sub-5min scan) | 5 | Platform/infra | 5 |
| **P6-E2** | SaaS scale (worker queue, sharding, hourly fleet) | 5 | Infra | 4 |
| **P6-E3** | Data residency (EU + US + private cell) | 5 | SaaS | 2 |
| **P6-E4** | GTM trust enablement (SOC2, ISO path, SLA) | 4 | Compliance + ops | 6 (parallel) |
| **P6-E5** | Ecosystem marketplace + connector certification | 6 | Integrations | 4 |
| **P6-E6** | Custom rule SDK + outcome benchmark dataset | 6 | Platform | 3 |
| **P6-E7** | Bug bounty + annual pen test cycle 2 | 4 | Security | 2 |
| **P6-E8** | Procurement complete sign-off | — | All | 2 |

---

## Dependency graph

```mermaid
flowchart TB
    P5[Phase 5 RC PASS]
    SOC2[SOC2 observation ongoing]
    P6BP[Phase 6 blueprint doc]

    E1[P6-E1 Scale scan]
    E2[P6-E2 SaaS workers]
    E3[P6-E3 Data residency]
    E4[P6-E4 GTM trust]
    E5[P6-E5 Marketplace]
    E6[P6-E6 Rule SDK]
    E7[P6-E7 Bug bounty]
    E8[P6-E8 Procurement sign-off]

    P5 --> P6BP
    P6BP --> E1
    P6BP --> E5
    E1 --> E2
    E2 --> E3
    SOC2 --> E4
    E1 --> E8
    E4 --> E8
    E5 --> E8
    E7 --> E8
    E3 --> E8
    E6 --> E8
```

---

## Layer scope (from master plan)

### Layer 4 — GTM trust (Venruk-the-vendor)

| Item | Owner | Timeline |
|---|---|---|
| SOC 2 Type II | Compliance + external auditor | 6–12 month observation — start at Phase 4 |
| ISO 27001 / FedRAMP path | Compliance | Phase 6 |
| 99.9% SLA + 24/7 support | Ops | Phase 6 |
| 3+ F500 reference customers | Sales + CS | Ongoing from Phase 4 pilots |
| Annual pen test + bug bounty | Security | Phase 5 start |

### Layer 5 — Operational scale

| Metric | Gen5 target | Parity target |
|---|---|---|
| Repos per org | 500 | 2,000+ |
| Large monorepo scan | < 15 min | < 5 min (incremental < 2 min) |
| Intelligence analyze | < 5 min | < 1 min incremental |
| Fleet snapshot | nightly | hourly (Enterprise) |
| Data residency | single region | EU + US + private cell |

**Engineering work:** incremental scan cache, parallel fleet analyze, store sharding, worker queue for SaaS.

### Layer 6 — Ecosystem moat

| Item | Details |
|---|---|
| Integration marketplace | Backstage, Jira, PagerDuty, Slack, SIEM connectors certified |
| Custom rule SDK | Org-specific reasoning rules (Semgrep-style extensibility for intelligence) |
| Partner channel | SI/security consultancies deploy Venruk |
| Outcome benchmark dataset | "Repos like yours improved X% after Y" — opt-in anonymized |

### Final governance gate (95–98 sign-off)

- **Privacy officer:** GDPR erasure tested at scale; DPA template; EU data residency verified
- **Audit officer:** SOC2 Type II report; signed bundle accepted by pilot auditor
- **CISO:** Pen test remediated; Gen5 action policy reviewed
- **Procurement:** RFP scorecard 95%+ vs retired specialist stack

---

## Sprint-by-sprint breakdown

### Sprint P6-1 (Weeks 1–2) — Blueprint + scale RFC

| Work | Epic | Deliverables |
|---|---|---|
| `PHASE6_ARCH_BLUEPRINT.md` | P6-E8 | Scale targets, marketplace crypto spec, residency model |
| Incremental scan cache design | P6-E1 | ADR: cache invalidation on commit SHA |
| Scale test harness (synthetic 500-repo fleet) | P6-E1 | Baseline metrics |
| SOC2 control evidence automation | P6-E4 | Quarterly access review script |

**Dependencies:** Phase 5 RC PASS

---

### Sprint P6-2 (Weeks 3–4) — Incremental scan cache

| Work | Epic | Deliverables |
|---|---|---|
| Git-aware incremental scan (changed files only) | P6-E1 | <2 min incremental target |
| Parallel scanner execution | P6-E1 | Worker pool in ScanService path |
| Store read path optimization | P6-E1 | Index hot findings |
| Monorepo benchmark CI gate | P6-E1 | <5 min full scan target |

**Dependencies:** P6-1; Gen1–Gen3 wiring W-E1 (ScanService persist) **required**

---

### Sprint P6-3 (Weeks 5–6) — Parallel fleet analyze

| Work | Epic | Deliverables |
|---|---|---|
| Fleet analyze parallelism (50→500 repos) | P6-E1 | Orchestrator batch mode |
| Intelligence analyze incremental | P6-E1 | <1 min re-analyze without re-scan |
| Staleness monitor at scale | P6-E1 | Policy window for 500+ repos |
| Load test report v1 | P6-E1 | Document bottlenecks |

**Dependencies:** P6-2

---

### Sprint P6-4 (Weeks 7–8) — Worker queue + SaaS jobs

| Work | Epic | Deliverables |
|---|---|---|
| Background job queue (scan, analyze, snapshot) | P6-E2 | Redis/SQS-class abstraction |
| SaaS tenant job isolation | P6-E2 | TenantContext on every job |
| Hourly fleet snapshot (Enterprise) | P6-E2 | Cron via control plane |
| Gen3 scheduled snapshots production | P6-E2 | Ties to wiring W-E5 |

**Dependencies:** P6-3; Phase 4 billing for metered jobs

---

### Sprint P6-5 (Weeks 9–10) — Store sharding + 2000-repo proof

| Work | Epic | Deliverables |
|---|---|---|
| Store sharding strategy (org-level partitions) | P6-E2 | PostgreSQL partition or tenant DB |
| 2000-repo synthetic proof | P6-E1 | Sub-5min large monorepo + fleet nightly |
| Production billing integration | P6-E2 | Stripe/class hooks (Phase 4 closeout) |
| Performance regression suite in CI | P6-E1 | Block merges on SLA breach |

**Dependencies:** P6-4  
**Exit:** Scale proof document for procurement

---

### Sprint P6-6 (Weeks 11–12) — Data residency

| Work | Epic | Deliverables |
|---|---|---|
| EU region tenant provisioning | P6-E3 | Data never leaves EU cell |
| US region default | P6-E3 | Existing pilot hardening |
| Private cell deployment guide | P6-E3 | On-prem + dedicated cloud |
| GDPR erasure at scale test | P6-E3 | 10k scan purge benchmark |

**Dependencies:** P6-5; Privacy officer review  
**Exit:** DPA template + residency demo

---

### Sprint P6-7 (Weeks 13–14) — Marketplace foundation

| Work | Epic | Deliverables |
|---|---|---|
| Marketplace registry + plugin manifest schema | P6-E5 | Extend Gen4 marketplace stub |
| Cryptographic plugin signing | P6-E5 | Deferred from Gen4 RC1 — now required |
| Connector certification pipeline | P6-E5 | Backstage, Jira, PagerDuty, Slack |
| SIEM export connector (Splunk/Datadog logs) | P6-E5 | Audit event forward |

**Dependencies:** P6-1 blueprint  
**Exit:** 4 certified connectors with signed manifests

---

### Sprint P6-8 (Weeks 15–16) — Marketplace GA + custom rules

| Work | Epic | Deliverables |
|---|---|---|
| Marketplace UI in dashboard | P6-E5 | Install/enable plugins |
| Custom rule SDK v1 | P6-E6 | Org-specific reasoning rules (Semgrep-style) |
| Rule pack publish workflow | P6-E6 | Version + signature |
| Partner channel docs | P6-E5 | SI/consultancy deploy guide |

**Dependencies:** P6-7

---

### Sprint P6-9 (Weeks 17–18) — Outcome benchmark dataset

| Work | Epic | Deliverables |
|---|---|---|
| Opt-in anonymized outcome aggregation | P6-E6 | Gen3 cross-tenant benchmark (privacy-safe) |
| "Repos like yours improved X%" UI | P6-E6 | Enterprise dashboard widget |
| Engineering Benchmark production | P6-E6 | Close Phase 4G.4 |
| ISO 27001 gap assessment doc | P6-E4 | 70% overlap with SOC2 |

**Dependencies:** P6-6 GDPR; legal review on anonymization

---

### Sprint P6-10 (Weeks 19–20) — GTM trust engineering

| Work | Epic | Deliverables |
|---|---|---|
| 99.9% SLA monitoring + status page | P6-E4 | Ops runbooks |
| Incident response runbook + tabletop | P6-E4 | SOC2 CC7 evidence |
| Change management evidence (GitHub Actions) | P6-E4 | Approval workflow |
| Production JWKS SSO hardening | P6-E4 | Close Phase 4 gap |

**Dependencies:** SOC2 observation month 6+  
**Parallel:** ISO Stage 1 prep if SOC2 Type I done

---

### Sprint P6-11 (Weeks 21–22) — Security cycle 2

| Work | Epic | Deliverables |
|---|---|---|
| Annual pen test #2 (full scope + marketplace) | P6-E7 | External firm |
| Bug bounty launch (HackerOne/Bugcrowd) | P6-E7 | After Critical remediated |
| Gen5 action policy CISO review | P6-E7 | AutonomousEngine limits doc |
| Copilot prompt injection retest | P6-E7 | Evidence exfiltration scenarios |

**Dependencies:** P6-7 marketplace signing live

---

### Sprint P6-12 (Weeks 23–24) — FedRAMP path + enterprise ops

| Work | Epic | Deliverables |
|---|---|---|
| FedRAMP path document (no cert claim) | P6-E4 | Private cloud first stance |
| 24/7 support tier runbook | P6-E4 | Enterprise profile |
| F500 reference case study templates | P6-E4 | GTM enablement (3+ logos target) |
| On-prem parity verification | P6-E4 | Air-gapped + Ollama full demo |

**Dependencies:** GTM track (sales); not blocking code RC

---

### Sprint P6-13 (Weeks 25–26) — Integration hardening

| Work | Epic | Deliverables |
|---|---|---|
| Certified connector soak tests | P6-E5 | 30-day pilot |
| Marketplace revocation + rotation | P6-E5 | Compromised plugin response |
| Full-stack characterization suite | P6-E8 | 2400+ tests + Phase 6 scenarios |
| `docs/images/version6_procurement_complete/` | P6-E8 | Final architecture diagrams |

**Dependencies:** P6-8, P6-11

---

### Sprint P6-14 (Weeks 27–28) — Governance evidence pack

| Work | Epic | Deliverables |
|---|---|---|
| Procurement RFP scorecard automation | P6-E8 | 95%+ vs retired stack |
| Privacy officer sign-off pack | P6-E8 | GDPR, DPA, residency |
| Audit officer pack | P6-E8 | SOC2 Type II report (if observation complete) |
| Security officer pack | P6-E8 | Pen test + bug bounty evidence |

**Dependencies:** Must-pause items (SOC2, F500 refs) — **cannot fake in code**

---

### Sprint P6-15 to P6-16 (Weeks 29–32) — Observation buffer + remediation

| Work | Epic | Deliverables |
|---|---|---|
| SOC2 observation gap remediation | P6-E4 | Control failures from auditor |
| Scale production tuning from pilot feedback | P6-E1/E2 | Real customer load |
| Marketplace v1.1 (partner connectors) | P6-E5 | PagerDuty, Slack GA |
| Reference customer outcome metrics | P6-E6 | Gen3 before/after from pilots |

**Note:** These sprints are **calendar-buffer** for external gates (auditor, customers). Engineering continues; sign-off may wait.

---

### Sprint P6-17 (Weeks 33–34) — Reject-first Phase 6 audit

| Work | Epic | Deliverables |
|---|---|---|
| Audit vs `PHASE6_ARCH_BLUEPRINT.md` | P6-E8 | Omission list → fix → re-audit |
| BUILD_STATUS_GAP_MATRIX ≥95% code items | P6-E8 | Living doc update |
| Principal Architect scale sign-off | P6-E8 | 2000-repo proof attached |

---

### Sprint P6-18 (Weeks 35–36) — Procurement complete sign-off

| Work | Epic | Deliverables |
|---|---|---|
| `PHASE6_PROCUREMENT_SIGNOFF.md` | P6-E8 | 95–98/100 score |
| Final governance gate | P6-E8 | Privacy, Audit, CISO, Procurement |
| North star verification | P6-E8 | Buyer can retire SonarQube + Sourcegraph + Backstage + LinearB + CodeRabbit + Vanta fragments |

**Exit criteria (master plan):**
- SOC2 Type II report in hand (or documented exception with Type I + observation end date)
- 3+ F500 references (GTM)
- Pen test remediated; bug bounty live
- Scale proof: 2000 repos, sub-5min scan, hourly fleet (Enterprise)

---

## Phase 6 vs must-pause (what code cannot finish)

| Item | Engineering sprints | External completion |
|---|---|---|
| SOC 2 Type II | P6-4, P6-10, P6-14–16 | Auditor observation 6–12 mo |
| F500 references | P6-12, P6-15 | Sales 6–18 mo |
| FedRAMP | P6-12 doc only | 12–24+ mo if pursued |
| Bug bounty | P6-11 launch | Ongoing |

---

## Timeline (Gantt)

```mermaid
gantt
    title Phase 6 Execution Timeline
    dateFormat YYYY-MM-DD
    section Scale
    P6-E1 Operational scale        :e1, 2028-09-01, 14w
    P6-E2 SaaS workers + sharding   :e2, 2028-10-15, 10w
    P6-E3 Data residency            :e3, 2028-12-01, 4w
    section Ecosystem
    P6-E5 Marketplace               :e5, 2028-11-01, 12w
    P6-E6 Rule SDK + benchmark      :e6, 2028-12-15, 8w
    section Trust
    P6-E4 GTM trust                 :e4, 2028-09-01, 20w
    P6-E7 Pen test + bug bounty     :e7, 2029-01-15, 4w
    section Signoff
    P6-E8 Procurement complete      :e8, 2029-03-01, 8w
```

---

## Must-pause parallel track (Gantt)

```mermaid
gantt
    title Must-Pause Items vs Phase 6 Engineering
    dateFormat YYYY-MM
    section Engineering
    Phase5_Parity        :2027-05, 6M
    Phase6_Scale         :2028-09, 9M
    section Process
    SOC2_observation     :2027-01, 12M
    First_pen_test       :2027-03, 2M
    F500_reference_pilots :2026-11, 18M
    Bug_bounty_launch    :2028-03, 6M
    FedRAMP_path_doc     :2029-01, 3M
```

---

## Team allocation (steady state)

| Role | Sprints | Focus |
|---|---|---|
| Platform/infra | 1–5, 15–16 | E1, E2 scale |
| SaaS/infra | 4–6 | E2, E3 residency |
| Integrations | 7–8, 13, 15 | E5 marketplace |
| Platform/SDK | 8–9 | E6 custom rules |
| Security | 11, 14 | E7 pen test, evidence |
| Compliance/ops | 1, 10, 12, 14–18 | E4 GTM trust |
| PM/architect | 1, 17–18 | Blueprint, RC, sign-off |

---

## Risks

| Risk | Mitigation |
|---|---|
| SOC2 observation not complete by P6-18 | Document Type I + observation end date; don't claim Type II early |
| Scale targets unmet | Incremental cache + parallel fleet; block Phase 6 RC until proof doc exists |
| Marketplace signing complexity | Start crypto spec in P6-1 blueprint; defer connector count if needed |
| F500 references lag | Engineering ships reference architecture + demo scripts; sales owns logos |
| ScanService persist skipped | Hard dependency from wiring W-E1 — blocks P6-2 |

---

## Related documents

| Document | Role |
|---|---|
| [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md) | Prerequisite phase |
| [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md) | W-E1 required before scale |
| [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md) | External gates |
| [GA11_ARCH_BLUEPRINT.md](GA11_ARCH_BLUEPRINT.md) | Gen5 + SaaS foundation |
