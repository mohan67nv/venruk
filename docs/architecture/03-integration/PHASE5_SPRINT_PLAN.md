# Phase 5 Sprint Plan — Full-Stack Parity Layers 1–3

**Status:** Planning document (no implementation)  
**Duration:** 26 weeks (13 two-week sprints)  
**Score target:** 90–92 → **93–95/100**  
**Goal:** Retire specialist tools in the daily dev workflow  

**References:**
- [PLATFORM_ROADMAP.md](../00-platform/PLATFORM_ROADMAP.md) — Phase 5 (Months 22–27)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)
- [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md)

**Team assumption:** 10–14 engineers (platform 3, backend 4, frontend 2, integrations 2, security 1, PM 1)

**Process gate (every sprint):** Reject-first gap audit against frozen blueprint → numbered omission list → implement RC1 only → re-audit until zero before sprint sign-off.

---

## Pre-Phase 5 entry gates

| Gate | Status | Blocks Phase 5? |
|---|---|---|
| Gen4 RC1 certified + frozen | ✅ Done | — |
| Gen1–Gen3 wiring marathon (recommended) | ⚠️ Not started | Soft block for Layer 3 dashboard; hard block for ScanService persist |
| Phase 4 billing + production JWKS SSO | ⚠️ ~68% | Blocks SaaS GitHub App multi-tenant; not solo/on-prem |
| Phase 5 blueprint doc (`PHASE5_ARCH_BLUEPRINT.md`) | ✅ **Frozen v1.0.0** (P5-1) | — |
| Pen test vendor engaged | ❌ Process | Soft block Sprint 9 (before GitHub App GA) |

---

## Epic map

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

## Layer scope (from master plan)

### Layer 1 — Specialist depth parity

| Domain | Benchmark | Implementation |
|---|---|---|
| Static analysis breadth | SonarQube, Semgrep | Rule pack expansion; language coverage matrix; CI scan SLA benchmarks |
| Dependency / SBOM | Snyk, FOSSA, Chainguard | SPDX/CycloneDX export; license policy engine; container signing correlation |
| Architecture intel | CAST, CodeScene | Gen3 UI: technical debt trends, hotspot evolution from Gen1 EvolutionEngine |
| Code search | Sourcegraph | Symbol/search CLI + API OR official Sourcegraph connector (integrate, don't rebuild index day one) |
| AI code review | CodeRabbit, Greptile | Gen4 PR comments grounded in evidence graph — not LLM-only diffs |
| Engineering analytics | LinearB, DX | DORA-compatible metrics export from Gen3 outcomes |

### Layer 2 — Runtime bridge

| Item | Implementation |
|---|---|
| Datadog / Sentry integration | Link production incidents → attack paths / findings (closes Gen3 outcome loop) |
| CI/CD deploy webhook | Map release SHA → scan snapshot |
| Optional k8s inventory feed | Enrich reachability with deployment boundaries |

**Principle:** Integrate APM; do not build APM.

### Layer 3 — Product surface

| Surface | Profile | Implementation |
|---|---|---|
| VS Code + JetBrains extensions | Solo+ | Inline reachability, explain, impact from store |
| GitHub/GitLab App | Team+ | Checks, PR comments, merge gate — zero CLI |
| Web dashboard (full) | Org+ | Copilot chat, fleet, trends, policy |
| Exec mobile view | Enterprise | Portfolio risk summary (optional) |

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
| Symbol/search CLI + API **or** Sourcegraph connector v1 | P5-E2 | Integrate, don't rebuild index day one |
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
**Exit:** Demo repo: PR → Check Run → block/pass without local CLI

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

## Team allocation (steady state)

| Role | Sprints | Focus |
|---|---|---|
| Platform/backend | 1–12 | E1, E2, E4, scan SLA |
| Integrations | 3–11 | E4, E5, E7 |
| Frontend | 4–10 | E2, E6 |
| AI/copilot | 5–7 | E3 |
| Security | 1, 6, 11 | Pen test, ZAP, remediation |
| PM/compliance | 1, 12–13 | Blueprint, RFP matrix, RC |

---

## Timeline (Gantt)

```mermaid
gantt
    title Phase 5 Execution Timeline
    dateFormat YYYY-MM-DD
    section Layer1
    P5-E1 Static + SBOM           :e1, 2027-03-01, 10w
    P5-E2 Arch UI + search         :e2, after e1, 4w
    P5-E3 AI review + DORA         :e3, 2027-04-01, 6w
    section Layer2
    P5-E4 Runtime bridge           :e4, 2027-04-01, 8w
    section Layer3
    P5-E5 GitHub App               :e5, 2027-05-15, 8w
    P5-E6 Full dashboard           :e6, 2027-06-01, 8w
    P5-E7 IDE extensions           :e7, 2027-07-01, 6w
    section Cert
    P5-E8 RC certification         :e8, 2027-08-15, 4w
```

---

## Risks

| Risk | Mitigation |
|---|---|
| GitHub App review delays | Start App registration Sprint 6; use Check Run on self-hosted runner first |
| IDE Marketplace pause | MCP-first; extension repos separate; don't block Phase 5 RC on JetBrains |
| Sourcegraph vs build index | Default to connector; CLI search only for solo/offline |
| Gen1–Gen3 wiring not done | Run wiring marathon **before** P5-7 (dashboard fleet) |
| Blueprint omission repeat | Blueprint + reject-first audit at Sprint 1 and 13 |

---

## Related documents

| Document | Role |
|---|---|
| [PHASE6_SPRINT_PLAN.md](PHASE6_SPRINT_PLAN.md) | Next phase after RC |
| [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md) | Prerequisite wiring |
| [gen4/G4_RC_CERTIFICATION_REPORT.md](gen4/G4_RC_CERTIFICATION_REPORT.md) | Gen4 entry gate |
| [PRODUCT_TIER_AND_ACCESS_MODEL.md](../04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md) | Layers 1–3 profiles |
