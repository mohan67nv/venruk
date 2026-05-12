Below are three **plan-only** documents: Phase 5 sprint breakdown, Phase 6 sprint breakdown, and Gen1–Gen3 wiring sprint plan. No implementation — planning artifacts only.

**Sources:** [venruk_master_plan.md](docs/architecture/00-platform/PLATFORM_ROADMAP.md), [BUILD_STATUS_GAP_MATRIX.md](docs/architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md), [GEN1_3_WIRING_GUIDE.md](docs/architecture/03-integration/GEN1_3_WIRING_GUIDE.md), [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](docs/architecture/00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)

**Sprint cadence assumption:** 2-week sprints, 10–14 engineers (platform 3, backend 4, frontend 2, integrations 2, security 1, PM 1).

**Process gate (every sprint):** Reject-first gap audit against frozen blueprint → numbered omission list → implement RC1 only → re-audit until zero before sprint sign-off.

---

# Document 1 — Phase 5 Sprint Plan (Months 22–27)

**Score target:** 90–92 → **93–95/100**  
**Duration:** 26 weeks (13 sprints)  
**Goal:** Retire specialist tools in the daily dev workflow (Layers 1–3)

## Pre-Phase 5 entry gates

| Gate | Status | Blocks Phase 5? |
|---|---|---|
| Gen4 RC1 certified + frozen | ✅ Done | — |
| Gen1–Gen3 wiring marathon (recommended) | ⚠️ Not started | Soft block for Layer 3 dashboard; hard block for ScanService persist |
| Phase 4 billing + production JWKS SSO | ⚠️ ~68% | Blocks SaaS GitHub App multi-tenant; not solo/on-prem |
| Phase 5 blueprint doc (`PHASE5_ARCH_BLUEPRINT.md`) | ❌ Not created | **Hard block Sprint 1** — same discipline as GA-10 |
| Pen test vendor engaged | ❌ Process | Soft block Sprint 9 (before GitHub App GA) |

---

## Epic map (Phase 5)

| Epic ID | Name | Layer | Owner | Est. sprints |
|---|---|---:|---|---:|
| **P5-E1** | Specialist depth — static analysis + SBOM | 1 | Backend/scanners | 3 |
| **P5-E2** | Architecture intel UI + code search | 1 | Backend + frontend | 2 |
| **P5-E3** | AI code review + DORA export | 1 | Copilot + Gen3 API | 2 |
| **P5-E4** | Runtime bridge (Datadog/Sentry/deploy) | 2 | Integrations | 2 |
| **P5-E5** | GitHub/GitLab App (Checks + PR gate) | 3 | Integrations + frontend | 3 |
| **P5-E6** | Full web dashboard (Org+) | 3 | Frontend | 3 |
| **P5-E7** | IDE extensions (MCP-first → VS Code v0.1) | 3 | Integrations | 2 |
| **P5-E8** | Phase 5 RC certification + diagrams | — | Architect + PM | 1 |

---

## Dependency graph

```mermaid
flowchart TB
    G4[Gen4 frozen]
    W123[Gen1-3 wiring marathon]
    P4[Phase 4 JWKS + billing]
    BP[Phase 5 blueprint doc]

    E1[P5-E1 Static + SBOM]
    E2[P5-E2 Arch UI + search]
    E3[P5-E3 AI review + DORA]
    E4[P5-E4 Runtime bridge]
    E5[P5-E5 GitHub App]
    E6[P5-E6 Full dashboard]
    E7[P5-E7 IDE extensions]
    RC[P5-E8 RC certify]

    G4 --> BP
    BP --> E1
    BP --> E4
    W123 --> E6
    W123 --> E5
    P4 --> E5
    E1 --> E3
    E2 --> E6
    E3 --> E5
    E4 --> E6
    E5 --> RC
    E6 --> RC
    E7 --> RC
    G4 --> E3
    G4 --> E7
```

---

## Sprint-by-sprint breakdown

### Sprint P5-1 (Weeks 1–2) — Blueprint + foundation

| Work | Epic | Deliverables |
|---|---|---|
| Create `PHASE5_ARCH_BLUEPRINT.md` (frozen contract) | P5-E8 | Layer 1–3 scope, API contracts, integration specs |
| Reject-first audit vs master plan + gap matrix | P5-E8 | Numbered omission list (target: 0 before coding surfaces) |
| Rule pack expansion RFC + language coverage matrix | P5-E1 | Doc + scanner registry additions plan |
| CI scan SLA benchmark harness | P5-E1 | Baseline timings in CI |

**Dependencies:** Gen4 frozen  
**Parallel (must-pause):** Engage pen test vendor (scope doc from ADR-002)

---

### Sprint P5-2 (Weeks 3–4) — Static analysis + SBOM start

| Work | Epic | Deliverables |
|---|---|---|
| Rule pack v1 expansion (Semgrep-class breadth) | P5-E1 | New rules; language matrix ≥80% of target langs |
| SPDX/CycloneDX export from store | P5-E1 | `venruk sbom export` or API endpoint |
| License policy engine v1 | P5-E1 | Policy evaluate against SBOM |
| OWASP ZAP in CI against API | — | Pen test prep |

**Dependencies:** P5-1 blueprint approved  
**Exit:** SBOM export demo; 3+ new rule packs green in CI

---

### Sprint P5-3 (Weeks 5–6) — SBOM complete + runtime bridge start

| Work | Epic | Deliverables |
|---|---|---|
| Container signing correlation (Chainguard-class stub) | P5-E1 | Link image digest → scan snapshot |
| Datadog webhook receiver + `RuntimeBridge` hardening | P5-E4 | Extend `integrations/runtime_bridge.py` |
| Sentry webhook receiver | P5-E4 | Stack trace → finding correlation |
| CI/CD deploy webhook (release SHA → scan) | P5-E4 | Map deploy event to store snapshot ID |

**Dependencies:** P5-2 SBOM export  
**Exit:** Incident → correlated finding integration test (mock payloads)

---

### Sprint P5-4 (Weeks 7–8) — Runtime bridge complete + arch intel UI

| Work | Epic | Deliverables |
|---|---|---|
| Optional k8s inventory feed (enrich reachability) | P5-E4 | Webhook or file import; no APM build |
| Gen3 UI: technical debt trends | P5-E2 | Dashboard panel from Gen1 EvolutionEngine via public API |
| Hotspot evolution chart | P5-E2 | Gen3 snapshot diff visualization |
| DORA metrics export schema | P5-E3 | JSON/CSV from Gen3 outcomes |

**Dependencies:** P5-3 runtime bridge; Gen1–Gen3 wiring S2 (dashboard) recommended  
**Exit:** Runtime incident demo script; debt trend visible in dashboard

---

### Sprint P5-5 (Weeks 9–10) — Code search + AI review depth

| Work | Epic | Deliverables |
|---|---|---|
| Symbol/search CLI + API **or** Sourcegraph connector v1 | P5-E2 | Integrate, don’t rebuild index day one |
| Gen4 PR review: evidence graph grounding audit | P5-E3 | Extend existing `review-pr --ai` |
| GitHub Check comment renderer (prep for App) | P5-E3 | Reuse PR_COMMENT format |
| Recommendation workflow (Phase 2B.7) wiring | P5-E3 | Gen3 outcome → Gen5 propose path |

**Dependencies:** P5-1; Gen4 frozen; wiring S4 (outcomes) optional  
**Exit:** Search returns symbol hits; PR comment cites PlatformResult IDs

---

### Sprint P5-6 (Weeks 11–12) — GitHub App core

| Work | Epic | Deliverables |
|---|---|---|
| GitHub App registration + manifest | P5-E5 | Separate app config; webhook secret |
| Check Run API: intelligence run on PR | P5-E5 | Zero CLI in CI |
| Merge gate: policy block on reachable CRITICAL | P5-E5 | Reuse PolicyEngine + store |
| GitLab equivalent (parity stub) | P5-E5 | Check/MR comment API |

**Dependencies:** P5-5 AI review; Phase 4 JWKS if multi-tenant SaaS App  
**Parallel:** First external pen test (scoped: API RBAC, store, copilot)  
**Exit:** Demo repo: PR → Check Run → block/ pass without local CLI

---

### Sprint P5-7 (Weeks 13–14) — GitHub App GA + dashboard fleet

| Work | Epic | Deliverables |
|---|---|---|
| GitHub App: installation flow + org settings | P5-E5 | Team+ profile |
| PR copilot comments via App (not only CLI) | P5-E5 | Gen4 GitHub integration |
| Dashboard: fleet health view | P5-E6 | `fabric.summary()`, stale repos |
| Dashboard: policy admin panel | P5-E6 | Org+ profile |

**Dependencies:** P5-6; Gen1–Gen3 wiring S2 (fleet view)  
**Exit:** 50-repo pilot path via App + dashboard fleet

---

### Sprint P5-8 (Weeks 15–16) — Full dashboard

| Work | Epic | Deliverables |
|---|---|---|
| Copilot chat in dashboard (Org+) | P5-E6 | Dashboard integration contract |
| Trends + compliance panels | P5-E6 | Gen3 + ComplianceReporter |
| Retire legacy dashboard cache path | P5-E6 | Store-only reads (ties to wiring S2) |
| Exec mobile view (optional, read-only) | P5-E6 | Portfolio risk summary PWA |

**Dependencies:** P5-7; wiring S2 complete  
**Exit:** Dashboard v2 from store only; no split-brain cache

---

### Sprint P5-9 (Weeks 17–18) — IDE MCP-first

| Work | Epic | Deliverables |
|---|---|---|
| MCP tool expansion: explain, impact, reachability inline | P5-E7 | `venruk mcp serve` tools |
| REST API parity for IDE clients | P5-E7 | `/explain`, `/impact` endpoints |
| VS Code extension v0.1 repo scaffold (separate repo) | P5-E7 | Command palette: "Explain finding" |
| JetBrains: deferred to P5-10 unless VS Code proves UX | P5-E7 | — |

**Dependencies:** P5-1; MCP server exists  
**Parallel:** IDE Marketplace publisher account setup  
**Exit:** Cursor/VS Code via MCP works; VS Code v0.1 internal dogfood

---

### Sprint P5-10 (Weeks 19–20) — IDE polish + specialist parity close

| Work | Epic | Deliverables |
|---|---|---|
| VS Code inline diagnostics (reachability hint) | P5-E7 | LSP-style hints from store |
| JetBrains plugin v0.1 (if VS Code validated) | P5-E7 | Same API surface |
| Static analysis SLA: sub-target on monorepo benchmark | P5-E1 | CI gate |
| RFP matrix update: Team+ line items | P5-E8 | No "requires separate vendor" for security/catalog/PR review |

**Dependencies:** P5-9  
**Exit:** RFP matrix draft 95%+ at Team+ level

---

### Sprint P5-11 (Weeks 21–22) — Hardening + pen test remediation

| Work | Epic | Deliverables |
|---|---|---|
| Pen test finding remediation | — | Critical/high closed |
| Cross-tenant API fuzz tests | — | Extend PostgreSQL RLS tests |
| GitHub App rate limit + retry | P5-E5 | Production hardening |
| Runtime bridge pilot customer doc | P5-E4 | Datadog/Sentry setup guide |

**Dependencies:** Pen test report from Sprint 6  
**Exit:** No open Critical pen test items

---

### Sprint P5-12 (Weeks 23–24) — Integration certification

| Work | Epic | Deliverables |
|---|---|---|
| End-to-end demo: incident → finding → copilot explain → Jira | P5-E4 + E3 | Closes Gen3 outcome loop |
| GitHub App + dashboard + IDE golden path test | P5-E8 | Characterization suite |
| `docs/images/version5_phase5_parity/` | P5-E8 | Workflow + roadmap diagrams |
| Update BUILD_STATUS_GAP_MATRIX | P5-E8 | Phase 5 → ~95% code items |

**Dependencies:** All epics feature-complete  
**Exit:** Internal procurement demo script passes 9/10 enterprise questions

---

### Sprint P5-13 (Weeks 25–26) — Phase 5 RC certification

| Work | Epic | Deliverables |
|---|---|---|
| Reject-first audit vs `PHASE5_ARCH_BLUEPRINT.md` | P5-E8 | Omission list → implement → re-audit until 0 |
| `PHASE5_RC_CERTIFICATION_REPORT.md` | P5-E8 | PASS/FAIL with score |
| Governance checkpoint: Privacy + Security sign-off | P5-E8 | Runtime bridge data handling reviewed |
| Phase 6 kickoff readiness review | — | Scale + SOC2 observation status |

**Dependencies:** P5-12  
**Exit criteria (master plan):**
- RFP matrix: no separate vendor for security, catalog, PR review at Team+
- Runtime incident → linked finding demo with Datadog/Sentry pilot

---

## Phase 5 team allocation (steady state)

| Role | Sprints | Focus |
|---|---|---|
| Platform/backend | 1–12 | E1, E2, E4, scan SLA |
| Integrations | 3–11 | E4, E5, E7 |
| Frontend | 4–10 | E2, E6 |
| AI/copilot | 5–7 | E3 |
| Security | 1, 6, 11 | Pen test, ZAP, remediation |
| PM/compliance | 1, 12–13 | Blueprint, RFP matrix, RC |

---

## Phase 5 risks

| Risk | Mitigation |
|---|---|
| GitHub App review delays | Start App registration Sprint 6; use Check Run on self-hosted runner first |
| IDE Marketplace pause | MCP-first; extension repos separate; don’t block Phase 5 RC on JetBrains |
| Sourcegraph vs build index | Default to connector; CLI search only for solo/offline |
| Gen1–Gen3 wiring not done | Run wiring marathon **before** P5-7 (dashboard fleet) |
| 89-class omission repeat | Blueprint + reject-first audit at Sprint 1 and 13 |

---

# Document 2 — Phase 6 Sprint Plan (Months 28–36)

**Score target:** 93–95 → **95–98/100**  
**Duration:** 36 weeks (18 sprints)  
**Goal:** F500 procurement-complete (Layers 4–6)

## Pre-Phase 6 entry gates

| Gate | Required evidence |
|---|---|
| Phase 5 RC certified | `PHASE5_RC_CERTIFICATION_REPORT.md` PASS |
| SOC 2 observation started | Auditor engaged Phase 4; ≥3 months observation |
| Pen test remediated | No Critical open |
| 3 design partners active | F500 pilot track (GTM, not code) |

---

## Epic map (Phase 6)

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

**Dependencies:** P6-1; Gen1–Gen3 wiring S1 (ScanService persist) **required**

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
| Gen3 scheduled snapshots production | P6-E2 | Ties to wiring S5 |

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

# Document 3 — Gen1–Gen3 Wiring Sprint Plan

**Rule:** No changes under `src/venruk/intelligence/`, `fabric/`, `learning/` except Principal Architect–approved bug fixes. **Composition only** at boundaries.

**Duration:** 8 weeks (4 sprints) — can run **before Phase 5 Sprint 7** or **in parallel with P5-1 through P5-4**  
**Score impact:** Closes Phase 1 (~88%→95%) and Phase 2 (~62%→75%) wiring debt; unblocks dashboard + GitHub App

---

## Wiring epic map

| Epic ID | Name | Closes | Est. |
|---|---|---|---|
| **W-E1** | ScanService direct persist | Phase 1.1 | 1 sprint |
| **W-E2** | Dashboard store-only + fleet view | Phase 1.8, 2C.1 | 1 sprint |
| **W-E3** | Orchestrator auto-inject Gen2 fabric | Copilot org context | 0.5 sprint |
| **W-E4** | Outcomes webhooks | Phase 2B.7, 5 prep | 1 sprint |
| **W-E5** | Gen3 scheduled snapshots (cron) | Phase 2B.5 | 0.5 sprint |
| **W-E6** | Store read RBAC (TF-3 complete) | Phase 2A.2 | 1 sprint |

---

## Dependency graph

```mermaid
flowchart LR
    W1[W-E1 ScanService persist]
    W2[W-E2 Dashboard]
    W3[W-E3 Fabric inject]
    W4[W-E4 Outcomes webhooks]
    W5[W-E5 Gen3 cron]
    W6[W-E6 Store RBAC]

    W1 --> W2
    W1 --> W6
    W3 --> W2
    W4 --> W5
    W2 --> P5[P5-E6 Dashboard]
    W1 --> P6[P6-E1 Scale]
```

---

## Sprint W-1 (Weeks 1–2) — ScanService persist (W-E1)

**Goal:** Single write path — every scan through ScanService persists to store.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Hook `save_scan()` in ScanService after scan completes | `src/venruk/app/scan_service.py` | `intelligence/*` |
| Respect `--no-store` / profile gating | `src/venruk/cli/commands/scan.py` | — |
| Route Orchestrator through ScanService (not duplicate persist) | `src/venruk/app/runtime_orchestrator.py` | — |
| Remove duplicate persist from CLI-only paths where orchestrator owns it | `src/venruk/cli/commands/intelligence.py`, `ci.py` | — |
| Integration test: scan → store → load → analyze deterministic | `tests/unit/app/test_scan_service.py`, new `tests/integration/test_scan_store_wiring.py` | — |

**Exit criteria:**
- `venruk intelligence run` and `venruk scan` both persist via same ScanService path
- Characterization test green
- Gap matrix 1.1 → ✅ Done

**ADR:** None if using existing `save_scan()` public API

---

## Sprint W-2 (Weeks 3–4) — Dashboard store-only + fleet (W-E2, W-E3)

**Goal:** Dashboard reads store + fleet registry only; copilot gets fabric on Team+ automatically.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Retire legacy cache reads | `src/venruk/dashboard/server.py`, `src/venruk/core/cache.py` (deprecate call sites) | — |
| Consolidate on `/api/sync-store` or direct store read | `src/venruk/dashboard/store_sync.py` | — |
| Fleet health API: summary + stale repos | `src/venruk/dashboard/server.py`, `src/venruk/api/server.py` | `fabric/*` internals |
| Fleet UI panels | `src/venruk/dashboard/web/src/app/page.tsx`, new `FleetHealth.tsx` | — |
| Load fleet registry JSON | `src/venruk/fleet/persistence.py` (read only) | — |
| Auto-inject fabric on Team+ in orchestrator → copilot | `src/venruk/app/runtime_orchestrator.py`, `src/venruk/copilot/context/builder.py` (caller side) | `copilot/` engine logic |
| Profile-aware: hide fleet for Solo | `src/venruk/app/deployment_profile.py` | — |

**Exit criteria:**
- No dashboard code path reads `core/cache.py` for intelligence data
- Fleet view shows registered repos + staleness
- Copilot org questions work without caller passing fabric manually
- Gap matrix 1.8, 2C.1 → ✅ Done

---

## Sprint W-3 (Weeks 5–6) — Outcomes webhooks + recommendations (W-E4)

**Goal:** Gen5 actions and Gen3 outcomes notify external systems; recommendation workflow closed.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Create outcomes integration module | `src/venruk/integrations/outcomes.py` (new) | `learning/*` internals |
| Emit from AutonomousEngine audit tail | `src/venruk/autonomous/engine.py` | — |
| Webhook config in `venruk.yaml` | `src/venruk/config/schema.py` or profile config | — |
| Slack + PagerDuty stub adapters | `src/venruk/integrations/outcomes.py` | — |
| Recommendation export → Gen5 propose | `src/venruk/cli/commands/learning.py`, `autonomous/engine.py` | Gen3 OutcomeEngine internals |
| Jira outcome status sync (ADOPTED/IGNORED) | `src/venruk/integrations/jira.py` | — |

**Exit criteria:**
- Approve autonomous action → webhook fires with audit ID
- Gen3 recommendation → propose → Jira ticket → outcome tracked
- Gap matrix 2B.7 → ✅ Done

**ADR:** Only if new public webhook schema needs documenting

---

## Sprint W-4 (Weeks 7–8) — Gen3 cron + store RBAC (W-E5, W-E6)

**Goal:** Scheduled snapshots in production; TF-3 enforced at store read boundary.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| GitHub Action / cron template for snapshots | `.github/workflows/venruk-learning-snapshot.yml` (new), `cli/commands/learning.py` | `learning/snapshot.py` |
| SaaS scheduler hook (stub for Phase 6 queue) | `src/venruk/saas/control_plane.py` | — |
| RBAC on store read: `IdentityContext` check | `src/venruk/store/_filesystem.py`, `store/_postgres.py` | Store schema internals |
| Wire identity from API → store | `src/venruk/api/server.py`, `src/venruk/trust/identity.py` | — |
| Cross-tenant read denial tests | `tests/unit/store/test_rbac_read.py` (new) | — |
| Update GEN1_3_WIRING_REVIEW.md | `docs/architecture/03-integration/GEN1_3_WIRING_REVIEW.md` | — |

**Exit criteria:**
- Nightly snapshot runs via documented cron
- Store read returns 403 on tenant mismatch
- Gap matrix 2A.2, 2B.5 → ✅ Done
- Wiring review: all boundaries ✅ or explicitly deferred with ADR

---

## Wiring sprint summary table

| Sprint | Epics | Primary files | Phase unblocked |
|---|---|---|---|
| W-1 | W-E1 | `scan_service.py`, `runtime_orchestrator.py`, `scan.py` | P6 scale, nervous system complete |
| W-2 | W-E2, W-E3 | `dashboard/*`, `api/server.py`, `runtime_orchestrator.py` | P5-E6, P5-E7 |
| W-3 | W-E4 | `integrations/outcomes.py`, `autonomous/engine.py`, `jira.py` | P5-E3 recommendations |
| W-4 | W-E5, W-E6 | `learning.py`, `store/*`, `trust/identity.py` | P6-E4 cron, SOC2 RBAC evidence |

---

## Recommended scheduling vs Phase 5

```mermaid
gantt
    title Gen1-3 Wiring vs Phase 5
    dateFormat YYYY-MM-DD
    section Wiring
    W-1 ScanService        :w1, 2026-07-01, 2w
    W-2 Dashboard+Fleet    :w2, after w1, 2w
    W-3 Outcomes           :w3, after w2, 2w
    W-4 Cron+RBAC          :w4, after w3, 2w
    section Phase5
    P5-1 Blueprint         :p1, 2026-07-01, 2w
    P5-2 to P5-4 Layer1+2  :p2, after p1, 6w
    P5-5 to P5-8 Surfaces  :p5, after w2, 8w
```

**Critical path:** Complete **W-1 before P6**; complete **W-2 before P5-7** (dashboard fleet + GitHub App demo).

---

## Wiring compliance checklist (end of W-4)

| Boundary | Target |
|---|---|
| Scan → Store | ✅ ScanService single path |
| Store → ContextProvider | ✅ unchanged |
| Gen1 → Copilot | ✅ unchanged |
| Gen2 → Copilot | ✅ auto-inject Team+ |
| Gen3 → Copilot | ✅ unchanged |
| Gen3 ← ConversationSnapshot | ✅ unchanged |
| Dashboard → Store | ✅ no legacy cache |
| Fleet → Dashboard | ✅ fleet view live |
| Outcomes webhooks | ✅ Slack/PagerDuty/Jira stubs |
| PolicyEngine → PR gate | ✅ unchanged |
| Store read RBAC | ✅ TF-3 complete |

---

## What I will remember for future sprints

1. **Reject-first gap audit** against frozen blueprint before any freeze/complete claim  
2. **Blueprint doc first** for Phase 5 and Phase 6 (same discipline as GA-10)  
3. **Gen1–Gen3 wiring marathon** before Phase 5 dashboard/GitHub App sprints  
4. **Update** `BUILD_STATUS_GAP_MATRIX.md` + `docs/images/versionN_*` after each sprint  

---

If you want these saved as repo docs (e.g. `docs/architecture/03-integration/PHASE5_SPRINT_PLAN.md`, `PHASE6_SPRINT_PLAN.md`, `GEN1_3_WIRING_SPRINT_PLAN.md`), say the word and I’ll add them without starting implementation.
