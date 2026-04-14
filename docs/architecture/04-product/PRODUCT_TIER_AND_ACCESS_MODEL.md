# Venruk Product Tier and Access Model

**Version:** 1.2  
**Status:** Architecture Planning Reference  
**Date:** 2026-06-26 (updated)  
**Audience:** Founders, product, engineering leadership, architects  
**Scope:** Strategic planning only — no code changes

**Related documents:**

- [PRODUCT_VISION.md](../00-platform/PRODUCT_VISION.md) — product vision and use cases by audience
- [ENTERPRISE_ARCHITECTURE_ASSESSMENT.md](ENTERPRISE_ARCHITECTURE_ASSESSMENT.md) — Principal Architect review and roadmap
- [GENERATIONS_AND_COMPETITIVE_POSITION.md](GENERATIONS_AND_COMPETITIVE_POSITION.md) — generation model and competitive analysis
- [VENRUK_PRODUCT_ARCHITECTURE.md](VENRUK_PRODUCT_ARCHITECTURE.md) — technical architecture map
- [PLATFORM_ENGINEERING_CONSTITUTION.md](../00-platform/PLATFORM_ENGINEERING_CONSTITUTION.md) — permanent engineering principles

---

## 1. Executive Summary

Venruk serves solo developers, small teams, mid-market engineering organizations, and Fortune 500 enterprises. The correct model is:

**One platform. One codebase. Progressive capability activation by profile.**

- **Yes** — divide workflow and UX by user selection (what they see and run daily)
- **No** — do not fork the backend into separate products ("Venruk Lite" vs "Venruk Enterprise")

Solo developers need **engineering intelligence** (Gen1 memory, reasoning, reachability, explainability). They do not need **fleet intelligence** (Gen2 federation, org snapshots, multi-tenant RBAC) until they grow.

Companies need the **full depth** of Gen2, Gen3, Trust, and eventually Gen4/Gen5 — but on the **same engines**, orchestrated by profile, not rebuilt.

**Launch pillars:** Enterprise buyers focus on four operational pillars (CI gate, fleet, audit, memory). A launch with no serious flaws requires **twelve pillars** in three layers (Section 5). **Competitive position:** 74/100 today; 90–92/100 after Gen5 + SaaS defines the EIP category; **95–98/100** requires full-stack parity layers beyond generations (Section 15.2). **No vendor** has Venruk's exact end-to-end vision; several overlap on fragments (Sections 13–14).

---

## 2. Core Principle: Profiles, Not Products

```mermaid
flowchart TB
    subgraph one [OneVenrukPlatform]
        Scan[ScanPipeline]
        Store[IntelligenceStore]
        G1[Gen1_Platform]
        G2[Gen2_Fabric]
        G3[Gen3_Learning]
        Trust[TrustLayer]
    end

    Profile[DeploymentProfile]
    Orchestrator[IntelligenceRuntimeOrchestrator]

    Profile --> Orchestrator
    Orchestrator --> Scan --> Store --> G1
    G1 --> G2
    G2 --> G3
    Trust -.-> Store
    Trust -.-> G2

    subgraph profiles [ProfilesNotProducts]
        Solo[Solo_G1_local]
        Team[Team_G1_light_G2]
        Org[Organization_G1_G2_G3]
        Ent[Enterprise_full_Trust]
    end

    Solo --> Profile
    Team --> Profile
    Org --> Profile
    Ent --> Profile
```

| Layer | Approach |
|---|---|
| **Backend** | One platform, one codebase, same frozen Gen1–3 engines |
| **Activation** | `DeploymentProfile` selects which capability planes run |
| **UX / CLI** | Progressive disclosure — solo sees core commands; enterprise sees fleet, policy, audit |
| **Billing** (future) | Tier maps to profile + limits (repos, snapshots, seats) — not different engines |

### Anti-Patterns to Avoid

| Anti-pattern | Why it fails |
|---|---|
| "Venruk Scanner" as separate SKU | Erodes platform identity; solo devs never discover intelligence |
| "Venruk Enterprise" forked codebase | Violates compound intelligence; doubles maintenance forever |
| Hiding Gen1 from solo devs | Gen1 **is** the product for solo — memory, DNA, reasoning |
| Enterprise-only code paths inside frozen Gen1/2/3 | Breaks generational freeze; creates untestable matrix |
| 100% feature parity with every specialist tool | Integrate GitHub, Jira, Backstage, Datadog instead of replacing |

### Correct Pattern

Same `EngineeringIntelligencePlatform`, same `EngineeringIntelligenceFabric`, same `LearningFabric` — orchestrated by an **Intelligence Runtime Orchestrator** that reads `DeploymentProfile` and runs only enabled steps.

This is **composition**, not redesign — permitted by the Platform Engineering Constitution.

---

## 3. Does Solo Developer Need "Full Venruk"?

**No — solo dev does not need fleet. Yes — solo dev needs engineering intelligence.**

Venruk is an **Engineering Intelligence Platform** at every tier. The **scope** scales (repository → organization → enterprise), not the product category.

### What Solo Developers Need

| Capability | Why |
|---|---|
| Scan + reachability + attack paths | Better than raw SAST noise — only real exploit paths matter |
| Gen1 Repository Memory | Personal institutional memory across months of work |
| Repository DNA + patterns | "What kind of project is this?" |
| Reasoning + correlation | Deterministic recommendations without LLM randomness |
| Impact + explainability | "What breaks if I refactor this module?" |
| Gen4 Copilot (future) | "Explain my architecture" — grounded in one repo |

### What Solo Developers Do Not Need (Until They Grow)

| Enterprise-only capability | Why skip for solo |
|---|---|
| Gen2 fleet federation | One repo — no org to federate |
| Gen3 organization snapshots | No org timeline to capture |
| Multi-tenant RBAC | Single user |
| Policy engine (fleet-wide) | No fleet to govern |
| SIEM / signed audit bundles | No compliance team |
| GitHub org fleet onboarding | One or few repos |
| Gen5 autonomous engineering | No approval workflows at scale |

**Product truth:** A solo developer running `venruk scan` + Gen1 analyze + memory is using the **real Venruk product** — not a lite scanner.

---

## 4. Deployment Profiles (Four Tiers)

Four profiles — selectable at `venruk init` or SaaS signup, **upgradeable without data migration**.

```mermaid
flowchart LR
    Solo[Solo] --> Team[Team]
    Team --> Org[Organization]
    Org --> Ent[Enterprise]

    Solo -->|"upgrade preserves memory"| Team
    Team -->|"add repos and teams"| Org
    Org -->|"add trust and SaaS"| Ent
```

**Critical rule:** Upgrading profile **never resets memory**. Solo repository memory becomes organization memory when a second repo is registered — compound intelligence is preserved.

---

### Profile 1: Solo (`SOLO`)

| Field | Value |
|---|---|
| **Who** | 1 developer, 1–3 repos, local or CI |
| **Workflow** | `scan` → store → analyze → memory (single-repo loop) |
| **Active planes** | Write Plane + Gen1 only |
| **Generations** | Scan, Store, Gen1 Platform, Gen1 Memory |
| **Trust** | Local Intelligence Store, optional encryption |
| **Benchmark target** | Beat SonarQube/Snyk on **reachability + explainability** for single repo |

**Typical commands:** `venruk scan`, `venruk intelligence`, `venruk attack-path`, `venruk dashboard`

---

### Profile 2: Team (`TEAM`)

| Field | Value |
|---|---|
| **Who** | 5–30 engineers, 3–20 repos, one engineering team |
| **Workflow** | Solo workflow + PR gate + shared team memory + light capability search |
| **Active planes** | Write + Gen1 + light Gen2 (single workspace, not full fleet) |
| **Generations** | Gen1 full + Gen2 registry (limited repos) |
| **Trust** | Team RBAC (basic), audit log |
| **Benchmark target** | Beat Backstage manual catalog on **auto-discovered capabilities** |

**Added capabilities:** PR Intelligence Gate, basic policy ("block reachable CRITICAL"), team capability search

---

### Profile 3: Organization (`ORGANIZATION`)

| Field | Value |
|---|---|
| **Who** | 30–500 engineers, 20–200 repos, multiple teams and domains |
| **Workflow** | Full Gen1 + Gen2 + Gen3 scheduled snapshots |
| **Active planes** | All intelligence generations; Trust TF-2/3 partial |
| **Generations** | Gen1 + Gen2 + Gen3 |
| **Trust** | RBAC, retention policies, compliance mapping |
| **Benchmark target** | Beat Sourcegraph + spreadsheets on **cross-repo duplicates and org health** |

**Added capabilities:** Fleet registry, org health/portfolio/risk, learning snapshots, recommendation outcomes

---

### Profile 4: Enterprise (`ENTERPRISE`)

| Field | Value |
|---|---|
| **Who** | Fortune 500, 200–5000 repos, regulated industries |
| **Workflow** | Organization profile + policy engine + signed bundles + air-gapped option |
| **Active planes** | Full stack + Trust TF-1–17 + Gen4 Copilot + Gen5 (governed) |
| **Generations** | Gen1 + Gen2 + Gen3 + Gen4 + Gen5 |
| **Trust** | Multi-tenant isolation, SIEM export, GDPR/SOC2 controls, signed intelligence bundles |
| **Benchmark target** | **Define category** — no full-stack competitor |

**Added capabilities:** Policy engine (full), Standards Compliance Engine, air-gapped deployment, autonomous governed actions (Gen5)

---

## 5. Complete Pillar Framework (Not Four — Twelve)

The original four pillars (CI gate, fleet governance, audit trail, institutional memory) describe **what enterprises buy at procurement time**. They are necessary but **not sufficient** for a launch where no serious flaw remains.

Venruk requires **twelve pillars** across three layers. Profiles control **depth**, not whether the pillar exists in architecture.

```mermaid
flowchart TB
    subgraph ops [LayerA_EnterpriseOperations]
        P1[CI_Intelligence_Gate]
        P2[Fleet_Governance]
        P3[Audit_Trust_Trail]
        P4[Institutional_Memory]
    end

    subgraph intel [LayerB_IntelligenceDifferentiation]
        P5[Explainability_Evidence]
        P6[Deterministic_Reasoning]
        P7[Impact_Change_Safety]
        P8[Knowledge_Reuse_AntiDuplication]
    end

    subgraph plat [LayerC_PlatformTrustAndEcosystem]
        P9[Privacy_Data_Governance]
        P10[Compliance_Standards]
        P11[Integration_Ecosystem]
        P12[Temporal_Learning_Improvement]
    end

    ops --> intel --> plat
```

### 5.1 Layer A — Enterprise Operations (Original Four + Context)

These are the pillars enterprises explicitly evaluate in RFPs and security reviews.

| # | Pillar | What it means | Venruk lever | Solo | Team | Org | Enterprise |
|---|---|---|---|---|---|---|---|
| 1 | **CI intelligence gate** | Block merges with evidence, not noise | Reachability + Policy Engine | scan + block reachable CRITICAL | + team policy | + domain policies | + signed gate bundle |
| 2 | **Fleet governance** | Know state of all repos, teams, domains | Gen2 Fabric | — | light registry | full Gen2 | + staleness + standards |
| 3 | **Audit & trust trail** | Prove who saw what, when, why | PlatformProvenance + TF Audit | local provenance | team audit log | org export | SIEM + signed bundles |
| 4 | **Institutional memory** | Knowledge survives churn | Gen1 Memory + Gen3 Learning | repo memory | team memory | + trends | + outcomes + evidence graph |

### 5.2 Layer B — Intelligence Differentiation (What Makes Venruk Unimaginable)

No competitor ships all four together today. These pillars are **mandatory for category leadership**.

| # | Pillar | What it means | Venruk lever | Solo | Team | Org | Enterprise |
|---|---|---|---|---|---|---|---|
| 5 | **Explainability & evidence** | Every conclusion traceable to facts | ExplainabilityEngine + EvidenceGraph | explain finding | + decision evidence | + org evidence chains | audit-grade export |
| 6 | **Deterministic reasoning** | Same input → same output; no LLM roulette in core | ReasoningEngine + CorrelationEngine | yes | yes | yes | yes + AI governance wrapper for Gen4 |
| 7 | **Impact & change safety** | Know blast radius before changing code | ImpactPlatform + SimulationEngine | simulate change | + team impact | + cross-repo impact (Gen2) | + policy on risky changes |
| 8 | **Knowledge reuse & anti-duplication** | Stop rebuilding what already exists | CapabilityEngine + Gen2 federation | capability catalog | team search | duplicate detection | org-wide consolidation initiatives |

### 5.3 Layer C — Platform Trust & Ecosystem (Launch-Blockers if Missing)

From [TRUST_FOUNDATION.md](../01-core/TRUST_FOUNDATION.md) and enterprise procurement checklists. Without these, F500 deals fail even if intelligence is brilliant.

| # | Pillar | What it means | Venruk lever | Solo | Team | Org | Enterprise |
|---|---|---|---|---|---|---|---|
| 9 | **Privacy & data governance** | Code never leaves boundary; GDPR-ready | Local store + retention policy | local only | team boundary | org policies | multi-region + DPA |
| 10 | **Compliance & standards mapping** | Findings map to SOC2/ISO/NIST controls | Standards Compliance Engine (planned) | — | basic mapping | full mapping | certified control matrix |
| 11 | **Integration ecosystem** | Works inside existing toolchain | GitHub, Jira, Backstage, SARIF, MCP | CLI + SARIF | + PR checks | + fleet API | + SSO + SIEM + webhooks |
| 12 | **Temporal learning & improvement** | Platform gets smarter over time | Gen3 snapshots + OutcomeEngine | — | — | scheduled snapshots | full learning loop + benchmarks |

### 5.4 Twelve-Pillar Summary Matrix

| Pillar | Required for launch? | Built today? | Profile when fully operable |
|---|---|---|---|
| 1 CI intelligence gate | yes | partial | Team+ (after Tier 1 wiring) |
| 2 Fleet governance | yes | yes (Gen2 API) | Organization+ |
| 3 Audit & trust trail | yes | partial (provenance yes, TF audit no) | Enterprise |
| 4 Institutional memory | yes | yes (Gen1) | Solo+ |
| 5 Explainability & evidence | yes | yes (Gen1 + Gen3 graph) | Solo+ |
| 6 Deterministic reasoning | yes | yes | all profiles |
| 7 Impact & change safety | yes | yes (Gen1) | Solo+ |
| 8 Knowledge reuse & anti-duplication | yes | yes (Gen1 + Gen2) | Team+ / Org+ |
| 9 Privacy & data governance | yes | design only | Enterprise (TF implementation) |
| 10 Compliance & standards | yes for F500 | partial / planned | Enterprise |
| 11 Integration ecosystem | yes | partial (CLI, SARIF) | Team+ |
| 12 Temporal learning | yes for org scale | yes (Gen3 API) | Organization+ |

**Launch readiness rule:** All twelve pillars must have **architecture + minimum viable delivery** before claiming "enterprise-ready." Pillars 1, 3, 9, 10, 11 are the current gaps for F500 — not pillars 5–8 (intelligence depth), which are already strong.

### 5.5 What Was Missing from "Four Pillars Only"

| Missing pillar | Why it matters at launch |
|---|---|
| Explainability | Auditors and engineers ask "why?" — scanner-only products fail here |
| Deterministic reasoning | Enterprise will not trust LLM-only recommendations for architecture |
| Impact simulation | "Can I merge this?" requires blast radius, not just findings |
| Knowledge reuse | Core ROI story for mid-market and F500 — stop duplicate engineering |
| Privacy / GDPR | EU and regulated industries block deals without this |
| Compliance mapping | Security teams need SOC2 control IDs, not raw CVE lists |
| Integrations | Venruk must live in GitHub/Jira/Backstage, not replace them |
| Temporal learning | Without Gen3 wired, org buyers cannot prove improvement over time |

---

## 6. Backend Orchestration Model (Planning)

Two concepts for a future ADR — **not implementation in this document**.

### 6.1 `DeploymentProfile` (Enum)

```
SOLO | TEAM | ORGANIZATION | ENTERPRISE
```

Carried in:

- `venruk.yaml` (local config)
- SaaS tenant configuration (GA-11)
- `FabricConfig` (Gen2)
- Intelligence Runtime Orchestrator config

### 6.2 `IntelligenceRuntimeOrchestrator`

Single runtime entry that reads profile and executes only enabled steps. Lives **above** frozen generations — composition only.

| Step | Solo | Team | Org | Enterprise |
|---|---|---|---|---|
| scan + save_scan | yes | yes | yes | yes |
| Gen1 analyze + memory merge | yes | yes | yes | yes |
| Gen2 register + notify | no | optional | yes | yes |
| Gen3 snapshot_now | no | no | scheduled | scheduled + policy |
| Policy gate evaluation | no | basic | full | full + signed |
| Trust enforcement | minimal | RBAC | RBAC + retention | full TF pillars |
| Gen4 copilot session | optional | optional | yes | yes |
| Gen5 autonomous action | no | no | no | governed + approval |

```mermaid
sequenceDiagram
    participant User
    participant Orchestrator as IntelligenceRuntimeOrchestrator
    participant Scan as ScanPipeline
    participant Store as IntelligenceStore
    participant G1 as Gen1_Platform
    participant G2 as Gen2_Fabric
    participant G3 as Gen3_Learning

    User->>Orchestrator: run(profile=ORGANIZATION)
    Orchestrator->>Scan: execute
    Scan->>Store: save_scan
    Store->>G1: analyze + memory_merge
    G1->>G2: notify_scan_complete
    Note over G2,G3: Gen3 only if profile enables scheduled snapshot
    Orchestrator->>G3: snapshot_now if scheduled
    Orchestrator->>User: unified PlatformResult + diagnostics
```

Backend still loads all packages. Disabled steps **no-op** with a clear message if invoked manually on a lower profile.

---

## 7. UX Progressive Disclosure

### Onboarding (`venruk init`)

Ask (or infer from context):

1. **Just me / one repo** → Solo profile
2. **Small team / few repos** → Team profile
3. **Engineering org / many repos** → Organization profile
4. **Enterprise / compliance required** → Enterprise profile + trust wizard

### CLI Command Visibility by Profile

| Command group | Solo | Team | Org | Enterprise |
|---|---|---|---|---|
| `venruk scan` | yes | yes | yes | yes |
| `venruk intelligence` | yes | yes | yes | yes |
| `venruk attack-path` | yes | yes | yes | yes |
| `venruk dashboard` | yes | yes | yes | yes |
| `venruk review-pr` | optional | yes | yes | yes |
| `venruk fleet` | hidden | light | full | full |
| `venruk org` | hidden | hidden | full | full |
| `venruk learning` | hidden | hidden | full | full |
| `venruk policy` | hidden | basic | full | full |
| `venruk audit` | hidden | hidden | export | full |
| `venruk copilot` | hidden | optional | yes | yes |

**UX principle:** Show what matters for the user's scale. Never hide the intelligence loop (scan → analyze → memory) from anyone.

### Dashboard Views by Profile

| View | Solo | Team | Org | Enterprise |
|---|---|---|---|---|
| Findings + reachability | yes | yes | yes | yes |
| Attack paths | yes | yes | yes | yes |
| Repository DNA | yes | yes | yes | yes |
| CTO Score | yes | yes | yes | yes |
| Team capability map | — | yes | yes | yes |
| Org health / portfolio | — | — | yes | yes |
| Learning trends | — | — | yes | yes |
| Compliance dashboard | — | — | partial | yes |
| Fleet staleness | — | — | yes | yes |

---

## 8. Benchmark Strategy: Top in Every Area

You cannot be #1 versus every specialist on day one. You **can** be #1 in **compound engineering intelligence** by owning the right dimension at each tier.

**Strategy:**

- Win **Solo/Team** on depth (reachability, memory, explainability)
- Win **Organization** on federation and duplicate detection
- Win **Enterprise** on trust and compound data moat
- **Integrate** with GitHub, Jira, Backstage, Datadog — do not replace them

### Benchmark Matrix

Target: **Top 3 minimum** in each row; **#1 in category** for compound intelligence rows.

| Area | Competitor to beat | Venruk lever | Competitive profile |
|---|---|---|---|
| Security scanning | Snyk, Semgrep | Reachability + attack paths | Solo+ |
| Code quality | SonarQube | Quality scanner + Repository DNA | Solo+ |
| Architecture understanding | Manual docs, wikis | Repository DNA + patterns | Solo+ |
| Exploit path analysis | GitHub Advanced Security | Reachability V2 + AttackPathBuilder | Solo+ |
| Cross-repo duplicate capabilities | None (greenfield) | Gen2 KnowledgeFederationEngine | Organization+ |
| Engineering institutional memory | None | Gen1 Memory + Gen3 learning | Team+ |
| NL Q&A grounded in org code | Sourcegraph Cody | Gen4 Copilot + evidence graph | Organization+ |
| Compliance control mapping | Vanta (partial) | Standards Compliance Engine | Enterprise |
| CI/CD intelligence gate | GitHub Advanced Security | PR Intelligence Gate + Policy Engine | Team+ |
| Fleet governance | Backstage + spreadsheets | Gen2 health/portfolio/risk | Organization+ |
| Historical engineering trends | None | Gen3 snapshots + TrendEngine | Organization+ |
| Audit / trust in devtools | None | Trust Foundation + signed bundles | Enterprise |
| Air-gapped deployment | SonarQube on-prem | Local store + Ollama/DeepSeek | Enterprise |
| Recommendation outcome learning | None | Gen3 OutcomeEngine + feedback | Organization+ |
| Impact / blast radius simulation | None | Gen1 ImpactPlatform | Solo+ |

### Competitive Position by Profile (Target State)

| Profile | Primary win | Secondary win | Integrate with |
|---|---|---|---|
| **Solo** | Reachability + explainability | Personal memory | GitHub, IDE |
| **Team** | PR gate + capability discovery | Team memory | GitHub Actions, Slack |
| **Organization** | Fleet intelligence + duplicates | Learning trends | Backstage, Jira |
| **Enterprise** | Trust + compound moat | Governed autonomy | SIEM, SSO, Datadog |

---

## 9. Upgrade Path (Solo → Enterprise)

Upgrades must preserve all accumulated intelligence.

| Transition | What happens | Data preserved |
|---|---|---|
| Solo → Team | Enable team workspace, add repos to light registry | All Gen1 memory per repo |
| Team → Organization | Enable full Gen2 Fabric + Gen3 snapshots | All repo memories + registry |
| Organization → Enterprise | Enable Trust TF pillars, SaaS tenant, policy engine | All snapshots + learning history |

**Never:**

- Require re-scan to upgrade
- Reset Repository Memory on profile change
- Migrate to a different database schema per tier (same Intelligence Store)

**Always:**

- Same Platform Core contracts
- Same scan artifacts readable after upgrade
- Additive trust controls (Enterprise adds encryption/RBAC; does not rewrite store)

---

## 10. Relationship to Generations

| Generation | Solo | Team | Organization | Enterprise |
|---|---|---|---|---|
| Scan + Store | yes | yes | yes | yes |
| Gen1 Platform | yes | yes | yes | yes |
| Gen2 Fabric | no | light | yes | yes |
| Gen3 Learning | no | no | yes | yes |
| Gen4 Copilot | future | optional | yes | yes |
| Gen5 Autonomous | no | no | no | yes (governed) |

Generations are **frozen architectural layers**. Profiles are **runtime activation**. This separation is permanent.

---

## 11. Implementation Sequence (Planning Only)

Aligns with [ENTERPRISE_ARCHITECTURE_ASSESSMENT.md](ENTERPRISE_ARCHITECTURE_ASSESSMENT.md) Tier 1–3 roadmap:

| Phase | Delivers | Enables profile |
|---|---|---|
| **Tier 1** | scan→store wiring, `venruk intelligence run`, V1 P0 fixes | Solo + Team (operable) |
| **Tier 2** | RBAC, fleet onboarding, policy engine, integration API | Team + Organization |
| **Tier 3** | Gen4 Copilot, Gen5, Cloud SaaS (GA-11), Trust TF full | Enterprise |

Introduce `DeploymentProfile` in Tier 1 config (`venruk.yaml`) — even before SaaS — so local solo devs and enterprise pilots use the same model.

---

## 12. Summary Answers

| Question | Answer |
|---|---|
| Divide workflow by user selection? | **Yes in UX. No in backend fork.** |
| Solo dev needs full Venruk? | **Needs Gen1 intelligence. Does not need Gen2 fleet.** |
| One product or many? | **One product, four profiles.** |
| How to benchmark top everywhere? | **Own compound intelligence; integrate specialists; win by tier.** |
| What to build first? | **Wire nervous system (Tier 1), then profiles, then Trust, then Gen4/5.** |
| Are only four pillars important? | **No. Four are enterprise procurement pillars. Twelve are required for a defensible launch (Section 5).** |
| What was missing from four only? | **Explainability, deterministic reasoning, impact simulation, knowledge reuse, privacy/GDPR, compliance mapping, integrations, temporal learning.** |
| Who are competitors? | **No single competitor — fragments of SonarQube, Snyk, Semgrep, GHAS, Sourcegraph, Backstage, Cortex (Section 13).** |
| Where do we stand today? | **74/100 overall — best architecture, not yet best product in any single category except reachability depth (Section 13.3).** |
| Where after Gen5 + roadmap? | **90–92/100 — defines EIP category; no commercial full-stack equivalent exists today (Section 15).** |
| What to add for full-stack equivalent? | **Six layers beyond Gen5: specialist depth parity, runtime bridge, product surface, GTM trust, operational scale, ecosystem (Section 15.2). Target 95–98/100.** |
| Is anyone building the full stack? | **No company with the exact end-to-end vision. Closest overlap: Sourcegraph, CAST, CodeScene, GitHub, LinearB, Greptile, CodeRabbit (Sections 13.4–14).** |
| Does Venruk benefit developers / enterprises? | **Yes — solo saves triage hours; teams eliminate duplicate work; orgs get fleet intelligence; F500 gets audit-grade memory and governed AI (Section 16).** |
| Launch readiness? | **All twelve pillars at minimum viable depth; Tier 1 for Solo/Team, Tier 2 for Org, Trust + Gen4 for Enterprise (Section 17).** |

---

## 13. Competitor Landscape — Who We Compete With

Venruk does not have one competitor. It replaces **fragments** of many tools. Understanding each category prevents positioning mistakes.

### 13.1 Direct Competitors (Overlap with Venruk)

| Company / Product | Category | What they do well | Where Venruk wins | Where Venruk loses today |
|---|---|---|---|---|
| **SonarQube** (SonarSource) | SAST + quality | Market leader, IDE integration, rules breadth | Reachability, attack paths, reasoning, memory | Maturity, ecosystem, brand, SaaS polish |
| **Snyk** | SCA + SAST + container | Developer UX, fix PRs, dependency graph | Org federation, compound memory, explainability | Brand, integrations, enterprise sales |
| **Semgrep** | Lightweight SAST | Fast CI, custom rules, developer love | Deep graph, institutional memory, org intelligence | Speed to first finding, rule community |
| **GitHub Advanced Security** | Native GitHub security | Zero friction in GitHub UI | Cross-repo intelligence, learning, non-GitHub repos | Distribution inside GitHub |
| **Checkmarx / Veracode** | Enterprise SAST | Procurement trust, compliance reports | Modern architecture, reachability, AI-grounded copilot | Decades of enterprise relationships |
| **Sourcegraph + Cody** | Code search + AI Q&A | Code search at scale, NL queries | Evidence-backed answers, org memory, no hallucination in core | Search index maturity, Cody UX |
| **Backstage** (Spotify/CNCF) | Developer portal | Service catalog standard | Auto-discovered capabilities from code, not manual YAML | Plugin ecosystem, CNCF momentum |
| **Cortex / OpsLevel** | Engineering catalog | Scorecards, ownership | Code-derived DNA, risk, reasoning — not manual metadata | SaaS maturity, integrations |

### 13.2 Adjacent Competitors (Partial Overlap — Integrate, Don't Fight)

| Company / Product | Category | Relationship to Venruk |
|---|---|---|
| **Cursor / GitHub Copilot / Claude Code** | AI code generation | Complementary — Venruk explains/decides; they write code |
| **Datadog / Sentry / New Relic** | Runtime observability | Complementary — Venruk is design-time; they are production-time |
| **LinearB / Jellyfish / Swarmia** | Engineering metrics | Different data — Venruk is code intelligence, not DORA dashboards |
| **Vanta / Drata** | Compliance automation | Partial overlap — Venruk maps findings to controls; they audit process |
| **LaunchDarkly / Split** | Feature flags | No overlap |
| **Dependabot / Renovate** | Dependency updates | Venruk finds vulns; they fix versions — integrate |

### 13.3 Where Venruk Stands Today (Honest Scorecard)

| Dimension | vs SonarQube | vs Snyk | vs Sourcegraph | vs Backstage | Venruk score |
|---|---|---|---|---|---|
| Security finding detection | on par | on par | n/a | n/a | 75/100 |
| Reachability / exploit paths | **ahead** | **ahead** | n/a | n/a | 85/100 |
| Code quality | on par | n/a | n/a | n/a | 70/100 |
| Org-wide intelligence | **ahead** | partial | partial | manual | 80/100 (API only) |
| Institutional memory | **unique** | no | no | no | 85/100 (unwired) |
| NL copilot grounded in org | behind | behind | **ahead on evidence** | n/a | 40/100 (Gen4 planned) |
| Enterprise trust / SaaS | behind | behind | behind | behind | 45/100 |
| Developer UX / polish | behind | behind | on par | behind | 60/100 |
| **Overall product today** | — | — | — | — | **74/100** |

**Today:** Best-in-class **architecture** for compound engineering intelligence. Not yet best-in-class **product** in any single category except reachability depth and org intelligence API design.

### 13.4 Full Market Taxonomy (By Capability Layer)

Venruk spans layers that are normally sold as separate products. This taxonomy maps **every known partial competitor** to the Venruk generation it overlaps — not a fight list, a positioning map.

| Capability layer | Venruk generation | Partial competitors | Venruk relationship |
|---|---|---|---|
| **Repository intelligence / code understanding** | Gen1 | Sourcegraph, GitHub, JetBrains, Cursor, Codeium, Cognition AI (Devin) | Venruk reasons + remembers; they search or generate |
| **Code search / knowledge graphs** | Gen1 Knowledge + graph | Sourcegraph, Livegrep, OpenGrok | Venruk graph is finding-centric; search UX is a gap to close |
| **Static analysis / security** | Scan pipeline | Semgrep, Sonar, Snyk, Checkmarx, Veracode, Mend, Trivy | Venruk adds reachability + memory on top of findings |
| **Architecture intelligence** | Gen1 DNA + patterns | CAST, CodeScene, Harness | Venruk auto-discovers from code; CAST/CodeScene are depth benchmarks |
| **Dependency / software composition** | Scan (dependencies) | FOSSA, Anchore, Chainguard, Snyk | SBOM depth and supply-chain attestations are parity targets |
| **Engineering analytics** | Gen3 Learning | LinearB, DX, Swarmia, Haystack Analytics, Jellyfish | Venruk is code-derived intelligence, not DORA-only dashboards |
| **AI code review** | Gen4 Copilot (planned) + PR gate | Graphite, CodeRabbit, Greptile | Venruk grounds review in evidence graph, not LLM-only diff comments |
| **Knowledge / documentation** | Gen1 Memory + Gen4 | Stack Overflow, Atlassian, Notion | Venruk auto-builds institutional memory; docs tools are manual |
| **AI agents (general)** | Gen5 Autonomous (planned) | OpenAI, Anthropic, Google, Cognition AI | Venruk agents are governed by deterministic intelligence + Trust |
| **Developer portal / catalog** | Gen2 Federation | Backstage, Cortex, OpsLevel | Venruk catalog is code-derived, not YAML-maintained |
| **Runtime observability** | Integration (not core) | Datadog, Sentry, New Relic | Complementary — bridge needed for design-time ↔ production-time |
| **Compliance automation** | Trust + standards engine | Vanta, Drata | Venruk maps code findings to controls; they audit process |

### 13.5 Closest Competitors (Ranked by Overlap)

Independent assessment aligned with Venruk's generational scope. Ranked by **how many Venruk layers** each company touches — not by market size.

| Rank | Company | Overlap layers | What they have | What they lack vs Venruk |
|---:|---|---|---|---|
| 1 | **Sourcegraph** | Repo intelligence, search, AI Q&A (Cody) | Best-in-class code search at scale | No org federation, learning loop, trust/provenance, deterministic reasoning core |
| 2 | **CAST** | Architecture intelligence, technical debt | Deep structural analysis, enterprise trust | No scan→memory→learning compound loop; no multi-repo federation |
| 3 | **CodeScene** | Architecture intelligence, evolution | Behavioral code analysis, team metrics | No security reachability, org federation, or evidence copilot |
| 4 | **GitHub** | Repo intelligence, security (GHAS), AI (Copilot) | Distribution, native workflow, massive ecosystem | No cross-org compound memory, deterministic reasoning, learning fabric |
| 5 | **LinearB** | Engineering analytics, org visibility | DORA metrics, leadership dashboards | No code intelligence, reachability, or institutional memory from scans |
| 6 | **Greptile** | AI code review | Fast PR-level AI review | No accumulated org intelligence, federation, or audit-grade trust |
| 7 | **CodeRabbit** | AI code review | Developer-loved PR comments | Same as Greptile — point-in-time LLM, no evidence graph |

**Key insight:** Even the closest competitors (Sourcegraph, CAST) cover **two to three layers**. Venruk's vision spans **eight layers** from repository analysis through organizational learning, trust, copilot, and autonomous engineering. Success depends on execution and product-market fit — but the **architectural scope is broader than any single product on the market** we are aware of.

---

## 14. Is Any Company Building What Venruk Is Building?

**Short answer: No company has the exact same end-to-end vision.** Several overlap with parts of Venruk — see Section 13.4 for the full taxonomy and Section 13.5 for ranked closest competitors.

### 14.1 Partial Overlap Map

```mermaid
flowchart LR
    subgraph venruk [VenrukFullStack]
        Scan[Scan_plus_Graph]
        G1[Repo_Intelligence]
        G2[Org_Federation]
        G3[Temporal_Learning]
        Trust[Trust_Foundation]
        Copilot[Evidence_Copilot]
    end

    subgraph partial [PartialCompetitors]
        Sonar[SonarQube_Scan]
        Snyk[Snyk_Scan_plus_graph]
        SRC[Sourcegraph_Search]
        BS[Backstage_Catalog]
        GH[GitHub_Copilot]
    end

    Sonar -.->|scan only| Scan
    Snyk -.->|deps plus partial| Scan
    SRC -.->|search only| G1
    BS -.->|manual catalog| G2
    GH -.->|NL no memory| Copilot
```

| Venruk capability | Closest partial competitor | Gap |
|---|---|---|
| Scan + graph + reachability | GitHub Advanced Security + Semgrep | No reasoning, memory, or org federation |
| Repository DNA + reasoning | None at product level | Research / internal tools only at big tech |
| Org capability federation | Backstage + spreadsheets | Manual, not code-derived |
| Compound memory across scans | None commercial | Unique to Venruk design |
| Temporal learning + outcomes | None in devtools | Datadog-like but for code intelligence |
| Evidence-grounded copilot | Sourcegraph Cody | Cody searches code; Venruk reasons over accumulated intelligence |
| Trust + air-gapped + audit | SonarQube on-prem | No compound intelligence layer |

### 14.2 What Big Tech Builds Internally (Not Sold)

Google, Meta, Microsoft, and Amazon operate **internal** systems with fragments of Venruk:

- Code search (Google Piper/Crossover, Sourcegraph-like)
- Ownership graphs (internal catalogs)
- Security reachability (internal SAST pipelines)
- Architecture review bots (internal only)

**None sell** a unified Engineering Intelligence Platform to external customers. Venruk's opportunity is bringing **internal-big-tech intelligence** to every company — the same way Datadog brought Google SRE tooling to the market.

### 14.3 Category Venruk Will Define

**Engineering Intelligence Platform (EIP)** — not SAST, not catalog, not copilot alone:

```
EIP = Scan + Graph + Reasoning + Memory + Federation + Learning + Trust + Copilot
```

No vendor owns this category name today. First mover with a complete, wired product defines it.

### 14.4 What Is Unique About Venruk (Compound Architecture)

No existing platform known to us combines **all** of the following in one architecture:

| Unique element | Venruk implementation | Closest partial | Why partial is not equivalent |
|---|---|---|---|
| Repository Intelligence | Gen1 — DNA, reasoning, memory, impact | Sourcegraph, CAST | Search or static analysis only — no compound memory |
| Organization Intelligence | Gen2 — federation, duplicates, fleet health | Backstage, LinearB | Manual catalog or metrics-only — not code-derived |
| Engineering Learning | Gen3 — snapshots, trends, outcomes | CodeScene (partial) | Behavioral trends only — no scan-linked learning loop |
| Evidence Graph | Gen3 EvidenceGraph + Gen1 Explainability | None commercial | Cody searches code; does not accumulate evidence chains |
| Deterministic reasoning | Gen1 ReasoningEngine, CorrelationEngine | None in AI review tools | CodeRabbit/Greptile are LLM-first on diffs |
| Trust & provenance first-class | PlatformProvenance + Trust Foundation | SonarQube on-prem (partial) | Audit logs yes; compound intelligence provenance no |
| Multi-repository federation | Gen2 KnowledgeFederationEngine | Sourcegraph (search across repos) | Search ≠ capability deduplication + org DNA |
| AI Copilot on deterministic intelligence | Gen4 (planned) — evidence-grounded | Sourcegraph Cody, GitHub Copilot | NL without accumulated engineering intelligence substrate |
| Autonomous engineering layer | Gen5 (planned) — governed actions | Cognition AI Devin, general agents | General agents lack Trust, policy, and org memory guardrails |

**Most companies above specialize in one or two layers.** Venruk spans the entire engineering intelligence stack — repository analysis → organizational learning → AI-assisted decision support → governed autonomy. Whether it ultimately succeeds depends on execution and product-market fit; the **design scope is broader than any single product** we are aware of.

---

## 15. Where Venruk Will Be After Gen5 + Full Roadmap

| Milestone | Overall score | Category position | Comparable to |
|---|---:|---|---|
| **Today** (Gen1–3 built, unwired) | 74/100 | Advanced prototype | None — unique architecture |
| **After Tier 1** (scan→store, intelligence CLI) | 78/100 | Best single-repo intelligence | Beats SonarQube on depth for solo/team |
| **After Tier 2** (Trust partial, fleet, policy, API) | 84/100 | Org intelligence leader | Beats Backstage+Cortex on auto-discovery |
| **After Gen4 Copilot** | 88/100 | Evidence copilot category | Beats Cody on org-grounded answers |
| **After Gen5 + GA-11 SaaS** | 90–92/100 | **Defines EIP category** | No full-stack equivalent |

### 15.1 Post-Gen5 Competitive Matrix (Target)

| Capability | SonarQube | Snyk | Sourcegraph | Backstage | **Venruk Gen5** |
|---|---|---|---|---|---|
| Security + reachability | partial | partial | no | no | **yes** |
| Repo intelligence + memory | no | no | no | no | **yes** |
| Org federation + duplicates | no | partial | partial | manual | **yes** |
| Temporal learning + outcomes | no | no | no | no | **yes** |
| Evidence copilot | no | no | partial | no | **yes** |
| Governed autonomous actions | no | no | no | no | **yes** |
| Compound data moat | no | no | no | no | **yes** |
| Enterprise trust (TF full) | partial | partial | partial | partial | **yes** |

**Moat after Gen5:** Competitors can copy scanners. They cannot copy years of accumulated org memory, federated patterns, outcome learning, and evidence chains without running Venruk that long.

### 15.2 Path to Full-Stack Equivalent (95–98/100)

**Clarification:** "No full-stack equivalent" at 90–92/100 means **no vendor ships Venruk's compound EIP today** — not that Venruk is finished. After Gen5 + GA-11 SaaS, Venruk **defines a category no one else occupies**. Full-stack **equivalence** means a buyer could **retire the specialist tool stack** (SonarQube + Sourcegraph + Backstage + LinearB + CodeRabbit + Vanta fragments) and operate entirely on Venruk without meaningful capability loss.

That requires six additional layers beyond Gen5:

```mermaid
flowchart TB
    subgraph gen5 [Gen5_plus_SaaS_90_92]
        G1[Gen1_3_wired]
        G4[Gen4_Copilot]
        G5[Gen5_Autonomous]
        SaaS[GA11_MultiTenant]
        TF[Trust_Foundation]
    end

    subgraph full [FullStackParity_95_98]
        L1[Specialist_Depth_Parity]
        L2[Runtime_Bridge]
        L3[Product_Surface]
        L4[GTM_Trust]
        L5[Operational_Scale]
        L6[Ecosystem_Moat]
    end

    gen5 --> L1 --> L2 --> L3 --> L4 --> L5 --> L6
```

#### Layer 1 — Specialist Depth Parity (integrate or match, never fork)

Venruk does not need to beat every specialist at their core game on day one — but **full-stack equivalent** requires **no critical gap** a procurement team can cite.

| Specialist domain | Benchmark | What to add | Target |
|---|---|---|---|
| Static analysis breadth | SonarQube, Semgrep | Rule pack depth, language coverage, scan speed SLA | Top 3 in CI gate categories |
| Dependency / supply chain | Snyk, FOSSA, Chainguard | SBOM export, license policy, container signing correlation | Parity for Team+ |
| Architecture intelligence | CAST, CodeScene | Technical debt trends, hotspot evolution in Gen3 UI | Parity for Organization+ |
| Code search | Sourcegraph | Fast symbol/search UX OR deep Sourcegraph integration | Search never worse than "good enough" |
| AI code review UX | CodeRabbit, Greptile, Graphite | PR comment surface grounded in evidence graph (Gen4) | Preferred over LLM-only review |
| Engineering analytics | LinearB, DX | Export DORA-compatible metrics from Gen3 outcomes | Leadership dashboards without separate tool |

#### Layer 2 — Runtime Bridge (design-time ↔ production-time)

Venruk today is **design-time intelligence**. Full-stack equivalent closes the loop to production:

| Capability | What to add | Why |
|---|---|---|
| Runtime finding correlation | Datadog / Sentry / New Relic integration — link production incidents to code paths and attack paths | "This CVE was exploited" closes Gen3 outcome loop |
| Deploy ↔ scan linkage | CI/CD webhook — map release to scan snapshot | Prove which code version was live when incident occurred |
| Service topology import | Optional k8s/cloud inventory feed | Enrich reachability with actual deployment boundaries |

**Principle:** Integrate runtime tools; do not rebuild APM.

#### Layer 3 — Product Surface (where developers live daily)

Architecture at 90–92 without daily UX = prototype. Full-stack equivalent requires **surfaces competitors already own**:

| Surface | What to add | Profile |
|---|---|---|
| IDE extensions | VS Code + JetBrains — inline reachability, explain, impact | Solo+ |
| GitHub/GitLab native | Checks, PR comments, merge gate — zero CLI required | Team+ |
| Web dashboard (SaaS) | Fleet, trends, copilot chat, policy admin | Organization+ |
| Mobile / exec view | Optional — portfolio risk summary for leadership | Enterprise |

#### Layer 4 — GTM Trust (what F500 procurement requires)

Trust Foundation in code ≠ trust in market. Full-stack equivalent includes **Venruk-the-vendor** trust:

| Item | What to add |
|---|---|
| SOC 2 Type II | Venruk SaaS certified (not just customer control mapping) |
| ISO 27001 / FedRAMP path | For regulated industries |
| Enterprise SLA | 99.9% uptime, 24/7 support tier |
| Reference customers | 3+ F500 logos with public case studies |
| Pen test + bug bounty | Annual third-party security assessment |

#### Layer 5 — Operational Scale (prove it at fleet size)

| Dimension | Gen5 + SaaS target | Full-stack equivalent target |
|---|---|---|
| Repos per org | 500 | 2,000+ |
| Scan latency (large monorepo) | < 15 min | < 5 min (incremental < 2 min) |
| Intelligence analyze latency | < 5 min / repo | < 1 min (incremental, cached) |
| Fleet snapshot (Gen2+Gen3) | nightly | hourly option for Enterprise |
| Data residency | single region | EU + US + optional private cell |

#### Layer 6 — Ecosystem Moat (cannot be copied in one release)

| Capability | What to add |
|---|---|
| Integration marketplace | Backstage plugin, Jira, PagerDuty, Slack, SIEM connectors |
| Custom rule SDK | Teams publish org-specific reasoning rules (Semgrep-style extensibility for intelligence) |
| Partner channel | SIs and security consultancies deploy Venruk for clients |
| Outcome dataset | Anonymized benchmark — "repos like yours improved X% after Y" |

### 15.3 Score Progression Summary

| Stage | Score | Meaning |
|---|---:|---|
| Today | 74/100 | Strong brain, incomplete nervous system |
| Tier 1 wired | 78/100 | Best single-repo intelligence product |
| Tier 2 + Trust partial | 84/100 | Org intelligence leader |
| Gen4 Copilot | 88/100 | Evidence copilot category |
| **Gen5 + GA-11 SaaS** | **90–92/100** | **Defines EIP — no commercial equivalent; specialist gaps remain** |
| **+ Full-stack parity layers (15.2)** | **95–98/100** | **Buyer can retire specialist stack; Venruk is the platform of record** |
| Theoretical ceiling | 99/100 | Reserved — market moves, perfection is asymptotic |

**Honest framing:** Gen5 + SaaS makes Venruk **category-defining and unmatched in compound scope**. Full-stack equivalent makes Venruk **procurement-complete** — no RFP line item forces a second vendor.

---

## 16. Why Venruk Matters — Value by Audience

### 16.1 Solo Developer

| Without Venruk | With Venruk |
|---|---|
| Findings with no context ("SQLi somewhere") | Reachable findings with attack paths |
| Forgets why architecture decisions were made | Repository Memory remembers across months |
| Refactors blindly | Impact simulation before changing code |
| Rebuilds patterns from scratch | DNA + patterns show what kind of project this is |

**ROI:** Hours saved per week on security triage and refactor safety. Personal engineering CTO.

### 16.2 Small Team (5–30 engineers)

| Without Venruk | With Venruk |
|---|---|
| Duplicate auth/payment implementations | Capability search finds existing code |
| PR reviews miss cross-cutting risk | PR Intelligence Gate blocks reachable CRITICAL |
| No shared view of codebase health | Team memory + CTO Score trend |
| Onboarding takes weeks | DNA + capability map accelerates new hires |

**ROI:** 1–2 engineers worth of duplicate work eliminated per year. Faster, safer PRs.

### 16.3 Mid-Market Organization (30–500 engineers)

| Without Venruk | With Venruk |
|---|---|
| 50 repos, no fleet visibility | Org health, portfolio, risk dashboards |
| Architecture fragmentation invisible | Duplicate capability detection across repos |
| Security debt prioritized by noise | Reachability-ranked fleet risk |
| No proof engineering is improving | Gen3 trends and outcome tracking |

**ROI:** Platform team replaces spreadsheets + manual audits. Engineering leadership gets data-driven prioritization.

### 16.4 Fortune 500 Enterprise

| Without Venruk | With Venruk |
|---|---|
| Compliance audits require manual evidence | Signed intelligence bundles + SOC2 mapping |
| 500 repos, unknown stale state | Fleet staleness + standards enforcement |
| Knowledge lost in acquisitions and churn | Institutional memory persists across org changes |
| AI tools hallucinate architecture answers | Gen4 Copilot grounded in PlatformResult evidence |
| Air-gapped/regulated environments unserved | Local store + Ollama + full Trust Foundation |

**ROI:** Reduced audit cost, prevented incidents (reachable-only gates), eliminated duplicate engineering at scale, defensible AI governance.

### 16.5 Universal Value Proposition (One Sentence per Tier)

| Audience | Venruk is… |
|---|---|
| Solo developer | "The codebase that remembers and explains itself." |
| Small team | "Your automated tech lead — safer PRs, no duplicate work." |
| Organization | "Fleet intelligence — know what you have, what's risky, what's duplicated." |
| Enterprise | "Institutional engineering memory with audit-grade trust." |

---

## 17. Launch Readiness — Twelve Pillars Checklist

Use this before claiming "enterprise-ready" or "category leader." Target: **no pillar at zero** for Enterprise profile.

| # | Pillar | Launch minimum | Status today | Tier to complete |
|---|---|---|---|---|
| 1 | CI intelligence gate | store-backed PR gate | partial | Tier 1 |
| 2 | Fleet governance | Gen2 wired + UI | API only | Tier 2 |
| 3 | Audit & trust trail | TF audit + export | provenance only | Tier 2 |
| 4 | Institutional memory | scan→analyze→merge loop | API only | Tier 1 |
| 5 | Explainability | explain() on all conclusions | built | Tier 1 wiring |
| 6 | Deterministic reasoning | no LLM in core engines | built | done |
| 7 | Impact simulation | simulate_change() in CLI | built | Tier 1 UX |
| 8 | Knowledge reuse | capability search + dup detect | built | Tier 2 UX |
| 9 | Privacy & governance | retention + GDPR controls | RFC only | Tier 2 |
| 10 | Compliance mapping | SOC2 control matrix | planned | Tier 2 |
| 11 | Integration ecosystem | GitHub Check + SARIF + API | partial | Tier 2 |
| 12 | Temporal learning | scheduled snapshots + trends UI | API only | Tier 2 |

**Honest launch tiers:**

- **Solo/Team launch:** Pillars 1, 4, 5, 6, 7 must be wired (Tier 1)
- **Organization launch:** + pillars 2, 8, 11, 12 (Tier 2)
- **Enterprise launch:** all twelve at full depth (Tier 2 + Trust + Gen4)

---

## Appendix — Document Index

| Document | Purpose |
|---|---|
| [PRODUCT_VISION.md](../00-platform/PRODUCT_VISION.md) | Problem, audiences, use cases |
| [ENTERPRISE_ARCHITECTURE_ASSESSMENT.md](ENTERPRISE_ARCHITECTURE_ASSESSMENT.md) | Scores, flaws, Tier 1–3 roadmap |
| [GENERATIONS_AND_COMPETITIVE_POSITION.md](GENERATIONS_AND_COMPETITIVE_POSITION.md) | Gen1–5 and competitive analysis |
| [VENRUK_PRODUCT_ARCHITECTURE.md](VENRUK_PRODUCT_ARCHITECTURE.md) | Technical package map |
| [GA10_ARCH_BLUEPRINT.md](../02-generations/GA10_ARCH_BLUEPRINT.md) | Gen4 Copilot architecture |
| [TRUST_FOUNDATION.md](../01-core/TRUST_FOUNDATION.md) | 17 trust pillars |

---

*This document defines how Venruk serves every audience from solo developer to Fortune 500 without fragmenting the platform. It maps twelve launch pillars (not four), the full competitor taxonomy, closest-overlap ranking, the path from category definition (90–92) to full-stack equivalent (95–98), and value by audience. Implementation requires ADRs for `DeploymentProfile` and `IntelligenceRuntimeOrchestrator` before code changes.*
