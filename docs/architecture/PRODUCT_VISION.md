# Venruk Product Vision & Use Cases

**Version:** 1.0  
**Status:** Product Reference  
**Audience:** Founders, product, sales, engineers onboarding to Venruk  
**Related:** `VENRUK_PRODUCT_ARCHITECTURE.md`, `PLATFORM_ENGINEERING_CONSTITUTION.md`

---

## The Problem Venruk Solves

Most engineering tools answer **one question, once**:

- Linters: "Is this line wrong?"
- SAST: "Is this a vulnerability?"
- GitHub: "What changed in this PR?"
- ChatGPT: "Explain this code" (but it doesn't know *your* org)

They don't answer the questions that actually hurt teams over time:

| Pain | What teams ask |
|---|---|
| **Amnesia** | "We built auth 3 times in 5 repos — why didn't anyone know?" |
| **Ownership fog** | "Who owns rate limiting? Who do I ask before changing this?" |
| **Blast radius blindness** | "If I change this service, what breaks?" |
| **No institutional memory** | "Why was this architecture chosen? What happened last year?" |
| **Fleet chaos** | "Which of our 200 repos is the biggest risk? Where is duplicate work?" |
| **Untrusted AI** | "The AI said it's fine — but can I prove it?" |

**Venruk's North Star** (from the Platform Engineering Constitution):

> Transform repositories into **continuously evolving, trustworthy engineering knowledge** — not one-off scan reports.

Venruk is **not** a scanner or a linter. Scanning is how knowledge enters the system. The product is **intelligence that compounds**.

---

## How Venruk Actually Works

Think of Venruk as a **learning loop**, not a one-shot tool:

```
1. SCAN          Read the codebase → findings, graph, reachability, ownership
       ↓
2. PERSIST       Save to Intelligence Store (local .venruk/store/)
       ↓
3. UNDERSTAND    Gen1 engines reason: patterns, DNA, decisions, risks
       ↓
4. REMEMBER      Repository Memory accumulates — never forgets past scans
       ↓
5. FEDERATE      Gen2 connects many repos → org-wide view
       ↓
6. LEARN         Gen3 snapshots over time → trends, patterns, outcomes
       ↓
7. ASK           Gen4 Copilot (planned) → natural language, evidence-backed
```

**Key difference from competitors:** Scan #1 adds knowledge. Scan #100 adds **more** because cross-repo patterns, history, and memory compound. Static analysis tools don't get smarter about *your* org over 5 years. Venruk is designed to.

---

## Single Developer (1 repo)

### Their problem

- "I'm solo — I forget why I built things this way"
- "Is this security issue actually reachable?"
- "What breaks if I refactor this module?"
- "Am I duplicating something I already wrote 6 months ago?"

### How they use Venruk

```bash
venruk init
venruk scan --all
venruk dashboard          # see findings, risk, ownership
venruk attack-path        # trace exploit paths
```

### What they get (Gen1)

- Security + quality findings with **reachability** (not just "possible bug")
- **Attack paths** — how a finding could actually be exploited
- **Repository DNA** — profile of their codebase (patterns, maturity)
- **Reasoning** — deterministic recommendations ("weak testing here")
- **Impact simulation** — "what if I remove this module?"
- **Memory** — second scan remembers the first; trends emerge

**Value:** A personal **engineering CTO** that remembers their codebase and explains *why* things matter — not just *what* is wrong.

---

## Small Company (5–50 repos, 5–30 engineers)

### Their problem

- "Team A rebuilt auth while Team B already had it"
- "We don't know which repo is the riskiest"
- "New hire asks: where is our payment logic?"
- "PR reviews miss cross-service impact"
- "No shared view of capabilities across services"

### How they use Venruk

**Per repo (Gen1):**

```bash
# CI/CD on every merge
venruk scan --all
venruk review-pr . --ai
```

**Organization view (Gen2):**

- Register all repos in `EngineeringIntelligenceFabric`
- After each scan: `notify_scan_complete()` → federated org memory
- Use org APIs:
  - `organization_health_report()` — fleet health
  - `organization_search("authentication")` — find capability across repos
  - `organization_risks()` — aggregated risk
  - `capability_explorer()` — detect duplicate implementations

### Example questions Venruk answers

- "We have 3 payment implementations — consolidate?"
- "Platform team owns 40% of critical findings — prioritize?"
- "Repo X hasn't been scanned in 90 days — stale?"

**Value:** **Engineering governance without a platform team.** Small companies can't hire staff engineers to manually audit 30 repos — Venruk automates that intelligence.

---

## Enterprise (100–500+ repos, multiple teams/domains)

### Their problem

- Duplicate engineering at scale (same capability in 12 repos)
- Compliance (SOC2, GDPR) across a fleet nobody can manually review
- Architecture fragmentation — 15 different auth patterns
- Onboarding takes months ("where does anything live?")
- No audit trail for engineering decisions
- Air-gapped / multi-tenant / data residency requirements
- AI answers that can't be trusted in regulated environments

### How they use Venruk

**Deployment models** (from Trust Foundation):

| Model | How |
|---|---|
| **SaaS** | Central Venruk instance, repos connected via CI |
| **On-prem** | Self-hosted, data stays inside firewall |
| **Air-gapped** | Local scan + local store, Ollama/DeepSeek local — no cloud |

**Fleet operations (Gen2):**

```
500 repos registered → RepositoryRegistry
Each scan → RepositoryMemory (per repo, autonomous)
OrganizationMemory → federates without duplicating graphs
KnowledgeFederationEngine → detects cross-repo duplicates, conflicts
OrganizationReasoningEngine → org-level decisions & recommendations
OrganizationHealthEngine → 4-dimension health scores
EngineeringPortfolioEngine → view by team, domain, technology
OrganizationRiskEngine → fleet risk aggregation
```

**Historical intelligence (Gen3):**

```
Weekly snapshot_now() → immutable SHA-256 chained snapshots
"What changed in security posture over 6 months?"
"Are our recommendations being adopted?"
"Recurring pattern: ownership gaps in payment domain"
Evidence graph → every conclusion traceable to snapshots
```

**Future Copilot (Gen4):**

- "What does auth look like across the org?" → grounded in Gen2 federation
- "Show evidence for this risk" → ExplainabilityEngine + EvidenceGraph
- Every answer traceable to a `PlatformResult` — no hallucination

### Enterprise differentiators

| Capability | Why enterprises care |
|---|---|
| **Explainability** | Auditors ask "why?" — every decision has evidence chain |
| **Deterministic reasoning** | Same input → same output (no LLM randomness in core engines) |
| **Trust Foundation** | 17 pillars: privacy, compliance, replayability, staleness |
| **Platform Core** | Frozen contracts — upgrades don't break integrations |
| **Federation, not centralization** | 500 repos stay autonomous; org view coordinates |
| **Compound intelligence** | Value grows with every scan over years |

**Value:** An **institutional engineering memory** that survives team churn, acquisitions, and reorgs — with audit-grade trust.

---

## Who Uses What

| Capability | Solo dev | Small co | Enterprise |
|---|---|---|---|
| `venruk scan` | ✅ daily | ✅ CI/CD | ✅ CI/CD fleet-wide |
| Attack paths / reachability | ✅ | ✅ | ✅ |
| Repository DNA / patterns | ✅ | ✅ | ✅ |
| Repository Memory | ✅ grows over time | ✅ per repo | ✅ per repo |
| Org health / portfolio | — | ✅ Gen2 | ✅ Gen2 |
| Duplicate capability detection | — | ✅ | ✅ critical |
| Cross-repo search | — | ✅ | ✅ |
| Historical trends (Gen3) | — | optional | ✅ compliance |
| Air-gapped / on-prem | optional | optional | ✅ required |
| Copilot Q&A (Gen4) | future | future | future |

---

## Venruk vs What Teams Use Today

| Tool | What it does | What Venruk adds |
|---|---|---|
| **SonarQube / Snyk** | Find bugs/vulns | Reachability, attack paths, ownership, *why* it matters |
| **GitHub / GitLab** | Code hosting + basic search | Engineering intelligence, not just text search |
| **Backstage / Cortex** | Service catalog (manual) | Auto-discovered from code — capabilities, DNA, risks |
| **ChatGPT / Cursor** | Generate/explain code | Org-specific, evidence-backed, never hallucinates architecture |
| **Datadog / Sentry** | Runtime monitoring | *Design-time* intelligence — before code ships |

**Venruk's moat:** Intelligence that **compounds**. Competitors can copy a scanner. They can't copy years of accumulated org memory, federated patterns, and historical snapshots without running Venruk that long.

---

## One Sentence Per Audience

| Audience | Venruk is… |
|---|---|
| **Solo developer** | "My codebase's memory — it remembers, explains, and warns before I break things." |
| **Small company** | "Our automated engineering lead — finds duplicates, risks, and ownership gaps across all repos." |
| **Enterprise** | "Institutional engineering intelligence — auditable, federated, compound, and trustworthy at fleet scale." |

---

## Implementation Status vs Vision

| Layer | Status |
|---|---|
| Scan pipeline (graph, reachability, ownership) | ✅ Built |
| Intelligence Store | ✅ Built (scan → store wiring pending) |
| Gen1 Platform API | ✅ Built & certified |
| Gen2 Organization Fabric | ✅ Built & certified |
| Gen3 Learning Platform | ✅ Built & certified |
| Gen4 Copilot | 📋 Blueprint only |
| CLI (`scan`, `dashboard`, `review-pr`) | ✅ Works today |
| Enterprise dashboard | ✅ Exists |

**Today** a solo dev gets real value from `venruk scan` + dashboard + attack paths. The platform architecture (Gen1→3) is the engine that makes small-company and enterprise scale possible as CI fleet registration and snapshots are wired in.

---

*For technical architecture, see `VENRUK_PRODUCT_ARCHITECTURE.md`. For engineering principles, see `PLATFORM_ENGINEERING_CONSTITUTION.md`.*
