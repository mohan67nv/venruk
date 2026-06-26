# Venruk Build Status & Gap Matrix

**Reference:** [venruk_master_plan.md](venruk_master_plan.md)  
**Team assumption:** 20–25 engineers, 30–36 month calendar to 95–98/100  
**Last updated:** 2026-06-26 (Sprint 2 — Phase 3–4)  
**Gen1–Gen3:** FROZEN — wiring only at boundaries ([GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md))  
**Architecture diagrams:** [docs/images/README.md](../images/README.md) — versioned per sprint  
**Must-pause items:** [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](Must_pauseF500_SOC2_PenTest_Full_roadMap.md)

> **Living document:** Update this file after every implementation sprint. Add a row, bump percentages, and save new diagrams under `docs/images/versionN_*/`.

---

## Understanding the two score columns

| Column | Meaning | Can it reach 100? |
|---|---|---|
| **Plan score** (76, 78, 84…) | **Product maturity target** if that phase were fully complete — from [venruk_master_plan.md](venruk_master_plan.md). Cumulative: Phase 6 target = **95–98/100** procurement-complete. | Yes — that is the north star at end of each phase. |
| **Actual completion** (~75%, ~55%…) | **Implementation done today** for that phase's deliverables. | Approaches 100% per phase before moving on. |

**Why plan scores look "low" (76 vs 100):** They are **not** percentage complete. They are the **absolute product score** on a 0–100 enterprise readiness scale:

- **74** = starting point (Gen1–3 built, nervous system broken)
- **76** = Phase 0 exit (governance + P0 fixes)
- **78** = Phase 1 exit (wired scan→store→Gen1)
- **84** = Phase 2 exit (enterprise trust + fleet)
- **88** = Phase 3 exit (Gen4 copilot + TF-4/5)
- **90–92** = Phase 4 exit (Gen5 + SaaS)
- **95–98** = Phase 6 exit (procurement-complete vs SonarQube + Sourcegraph + Backstage + …)

**Overall roadmap completion** (last column) = weighted average of phase deliverables implemented — currently **~52–58%** of the full 30–36 month plan.

---

## Summary scorecard

| Phase | Plan target score | Phase deliverables done | Blockers to phase 100% |
|---:|---:|---:|---|
| 0 | 76 | **~80%** | Full 2400+ test suite CI sign-off |
| 1 | 78 | **~88%** | ScanService-level persist; retire legacy dashboard cache |
| 2 | 84 | **~62%** | GitHub Check App, recommendation workflow, store RBAC |
| 3 | 88 | **~72%** | Production KMS encryption, PostgreSQL RLS tests, GA-10D PR copilot |
| 4 | 90–92 | **~45%** | Production SaaS billing, live SSO, Gen5 Jira integration |
| 5 | 93–95 | **~5%** | IDE extensions, GitHub App, specialist parity |
| 6 | 95–98 | **~3%** | SOC2 observation, scale proof, GTM — see [Must_pause doc](Must_pauseF500_SOC2_PenTest_Full_roadMap.md) |

**Weighted overall implementation: ~52–58%**  
**Estimated product score if shipped today: ~82–84/100** (Team+ profile credible; not yet procurement-complete)

---

## Sprint version history

| Sprint | Folder | Phases | Key additions |
|---|---|---|---|
| v1 | [version1_tier1_nervous_system_wiring](../images/version1_tier1_nervous_system_wiring/) | 0–2 | Orchestrator, store, trust CLI, MCP, dashboard sync |
| v2 | [version2_phase3_4_gen4_gen5_saas](../images/version2_phase3_4_gen4_gen5_saas/) | 3–4 | EvidenceResolver, ConversationEngine, purge, PostgreSQL pilot, AutonomousEngine, SaaS CLI |
| v3 | TBD | 5 | Runtime bridge, GitHub App, IDE via MCP |
| v4 | TBD | 6 | Scale, marketplace, procurement gates |

---

## Phase 0 — Governance + correctness

| ID | Deliverable | Status | Notes |
|---|---|---|---|
| 0.1 | ADR Orchestrator | ✅ Done | `docs/adr/ADR-002-*.md` |
| 0.2 | ADR DeploymentProfile | ✅ Done | `docs/adr/ADR-003-*.md` |
| 0.3 | V1 P0 stabilization | ⚠️ Mostly | Verify P0.1–P0.4 in CI |
| 0.4 | V1 P0 performance | ⚠️ Mostly | Memoization + scoped AST exist |
| 0.5 | Security review gate | ✅ Done | ADR-002 appendix |

---

## Phase 1 — Wire nervous system

| ID | Deliverable | Status | Notes |
|---|---|---|---|
| 1.1 | Scan→Store | ⚠️ Partial | CLI persist; ScanService direct persist TBD |
| 1.2 | `venruk intelligence run` | ✅ Done | `runtime_orchestrator.py` |
| 1.3 | Orchestrator v1 | ✅ Done | Profile-aware gating |
| 1.4 | DeploymentProfile config | ⚠️ Partial | Schema done; progressive CLI disclosure incomplete |
| 1.5 | V1 P1 surface intelligence | ⚠️ Mostly | Metadata in scan |
| 1.6 | Scanner registry alignment | ✅ Done | Aliases in `constants.py` |
| 1.7 | PR Intelligence Gate v1 | ⚠️ Partial | Store persist + Gen1 explain + policy |
| 1.8 | Dashboard→Store | ⚠️ Partial | `/api/sync-store`; legacy cache path remains |
| — | GitHub Action template | ✅ Done | `.github/workflows/venruk-intelligence.yml` |

---

## Phase 2 — Enterprise readiness

| ID | Deliverable | Status | Notes |
|---|---|---|---|
| 2A.1 | TF-2 foundation fields | ⚠️ Partial | Integrity hash + audit on store write |
| 2A.2 | TF-3 RBAC at boundary | ⚠️ Partial | API header RBAC; store reads not gated |
| 2A.3 | Signed intelligence bundle | ✅ Done | `venruk trust export-bundle` |
| 2B.1 | Fleet register | ✅ Done | JSON registry |
| 2B.2 | Policy Engine | ⚠️ Partial | Logic; not domain-scoped |
| 2B.3 | Standards Compliance | ⚠️ Partial | Library + `compliance export` |
| 2B.4 | Integration API + MCP | ⚠️ Partial | REST v1.1 + `venruk mcp serve` |
| 2B.5 | Gen3 scheduled snapshots | ⚠️ Partial | `venruk learning snapshot`; cron TBD |
| 2B.6 | Fleet staleness | ✅ Done | CLI command |
| 2B.7 | Recommendation workflow | ❌ Not started | |
| 2C.1 | Dashboard v1 from store | ⚠️ Partial | sync-store endpoint |
| 2C.2 | GitHub Check integration | ❌ Not started | Phase 5 surface |
| 2C.3 | config_audit scanner | ✅ Done | Pattern-based scanner |

---

## Phase 3 — Gen4 + TF-4/5

| Epic | Status | Notes |
|---|---|---|
| GA-10A | ✅ Done | CopilotKernel, ContextBuilder, MockProvider |
| GA-10B | ✅ Done | ModelRouter, ConversationEngine, AIProviderAdapter |
| GA-10C | ✅ Done | EvidenceResolver, capabilities (risk/search/history) |
| GA-10D | ⚠️ Partial | ConversationSnapshot; MCP ✅; PR copilot TBD |
| Legacy copilot retired | ✅ Done | Store-backed; no `.venruk-memory.json` |
| TF-4 encryption + purge | ⚠️ Partial | Envelope placeholder + `venruk trust purge-scan` |
| TF-5 multi-tenant + RLS | ⚠️ Partial | PostgreSQLStore pilot; TenantIsolationGuard |
| TF-6 AIDecisionRecord | ✅ Done | Every copilot/autonomous model call logged |
| ComplianceReporter | ✅ Done | `venruk compliance export` |

---

## Phase 4 — Gen5 + SaaS

| Item | Status | Notes |
|---|---|---|
| GA-11-ARCH | ⚠️ Partial | `docs/architecture/GA11_ARCH_BLUEPRINT.md` |
| AutonomousEngine v1 | ✅ Done | propose → approve → execute; `venruk autonomous` |
| Action audit trail | ✅ Done | JSONL + TF audit events |
| SaaS control plane | ⚠️ Partial | `venruk saas provision|configure-sso|list` |
| Enterprise SSO | ⚠️ Partial | OIDC/SAML hooks; not production IdP |
| Engineering Benchmark | ⚠️ Partial | Opt-in pilot via `venruk saas benchmark` |
| Production billing | ❌ Not started | |
| Gen5 Jira live integration | ❌ Not started | Stub executor only |

---

## Phase 5 — Parity layers 1–3

| Item | Status |
|---|---|
| Specialist depth (SonarQube parity) | ❌ |
| Runtime bridge (Datadog/Sentry) | ⚠️ Stub |
| VS Code / JetBrains extensions | ❌ Pause — see [Must_pause doc](Must_pauseF500_SOC2_PenTest_Full_roadMap.md) |
| GitHub App (Checks) | ❌ |
| Full web dashboard | ⚠️ Partial |

---

## Phase 6 — Parity + procurement

| Item | Can code? | Notes |
|---|---|---|
| SOC 2 Type II | ❌ Process | [Must_pause doc](Must_pauseF500_SOC2_PenTest_Full_roadMap.md) |
| F500 references | ❌ GTM | Start pilots Phase 4 |
| Pen test / bug bounty | ❌ Process | Phase 5 |
| 2000 repos / sub-5min scan | ⚠️ Engineering | Phase 5+ |
| Marketplace connectors | ⚠️ Partial | Registry stub |

---

## Sprint 2 — issues fixed (recommended)

| Issue | Fix |
|---|---|
| Legacy copilot used cache + `.venruk-memory.json` | Migrated to GA-10 store-backed kernel |
| No evidence citations in copilot | EvidenceResolver + capabilities |
| No GDPR erasure path | `trust/purge.py` + `venruk trust purge-scan` |
| No auditor evidence package | ComplianceReporter + `venruk compliance export` |
| No Gen5 action governance | AutonomousEngine with approve gate + audit |
| No SaaS tenant provisioning | SaaSControlPlane + CLI |
| Diagrams not versioned | `docs/images/version1_*` and `version2_*` |
| Plan score confusion (76 vs %) | Documented above — maturity score not % complete |

---

## Completion table — all steps (%)

| Step | Area | % Done | Priority next |
|---:|---|---:|---|
| 1 | Phase 0 governance | **80%** | CI test suite gate |
| 2 | Phase 1 nervous system | **88%** | ScanService persist |
| 3 | Phase 2 enterprise | **62%** | GitHub Check, recommendations |
| 4 | Phase 3 Gen4 + trust | **72%** | PR copilot, KMS, tenant RLS tests |
| 5 | Phase 4 Gen5 + SaaS | **45%** | Live SSO, Jira, billing |
| 6 | Phase 5 specialist parity | **5%** | Runtime bridge, MCP-first IDE |
| 7 | Phase 6 procurement | **3%** | Auditor engagement (parallel) |
| — | **Overall roadmap** | **~55%** | Finish Phase 3–4 to 90%+ each |
| — | **Product score (est.)** | **~83/100** | Target 95–98 by Phase 6 |

---

## Recommended marathon order

1. **Phase 3 → 90%** — PR copilot, PostgreSQL RLS integration tests, KMS encryption  
2. **Phase 4 → 85%** — Jira connector, production SSO pilot, SaaS dashboard  
3. **Phase 1–2 cleanup** — ScanService persist, dashboard cache retirement  
4. **Gen1–Gen3 wiring review** — after Phase 4 frozen ([GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md))  
5. **Phase 5** — GitHub App, runtime bridge, rule packs  
6. **Phase 6 + Must-pause** — parallel auditor + pen test ([Must_pause doc](Must_pauseF500_SOC2_PenTest_Full_roadMap.md))
