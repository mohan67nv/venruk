---
name: Venruk Full-Stack Roadmap
overview: "A phased execution plan from tomorrow through 95–98/100 procurement-complete full-stack parity: wire the nervous system first (Tier 1), then enterprise trust and fleet (Tier 2), then Gen4/Gen5/SaaS (90–92), then six parity layers beyond Gen5. Sequenced for F500 governance gates (security, privacy, audit) at every phase boundary."
todos:
  - id: phase-0-governance
    content: "Phase 0 (Weeks 1-4): ADRs for Orchestrator + DeploymentProfile; V1 P0 stabilization; security review gate"
    status: completed
  - id: phase-1-tier1
    content: "Phase 1 (Months 2-3): scan→store, venruk intelligence run, Orchestrator v1, DeploymentProfile, PR gate, dashboard→store"
    status: completed
  - id: phase-2-tier2
    content: "Phase 2 (Months 4-9): TF-2/TF-3, fleet register, Policy Engine, Standards Compliance, Integration API, Gen3 snapshots, dashboard v1"
    status: completed
  - id: phase-3-gen4-trust
    content: "Phase 3 (Months 10-15): GA-10A-D Copilot (retire legacy copilot); TF-4 encryption; TF-5 multi-tenancy pilot"
    status: completed
  - id: phase-4-gen5-saas
    content: "Phase 4 (Months 16-21): GA-11-ARCH RFC; Gen5 governed actions; GA-11 multi-tenant SaaS; 12 pillars MVP complete"
    status: completed
  - id: phase-5-parity-123
    content: "Phase 5 (Months 22-27): Specialist depth parity, runtime bridge (Datadog/Sentry), IDE + GitHub App + full dashboard"
    status: completed
  - id: phase-6-parity-456
    content: "Phase 6 (Months 28-36): SOC2 Type II, scale to 2000 repos, ecosystem marketplace, 95-98 procurement sign-off"
    status: completed
isProject: false
---

# Venruk Master Execution Plan: Tomorrow → 95–98% Full-Stack Parity

**North star:** A Fortune 500 buyer can retire SonarQube + Sourcegraph + Backstage + LinearB + CodeRabbit + Vanta fragments and operate on Venruk alone.

**Current state:** 74/100 — Gen1–3 engines built; [scan does not persist to store](src/venruk/app/scan_service.py); legacy copilot uses `[.venruk-memory.json` + cache](src/venruk/cli/commands/copilot.py), not GA-10; Trust Foundation is RFC-only ([TRUST_FOUNDATION.md](docs/architecture/01-core/TRUST_FOUNDATION.md)).

**Governing principle (non-negotiable):** Fix the nervous system before adding brain. No Gen5 before Gen4 frozen. No SaaS before RBAC + tenant isolation tested. No LLM inside core reasoning engines.

**Assumed team (adjust timelines if smaller):** 10–14 engineers (platform, backend, frontend, integrations), 1 security architect, 1 privacy/compliance lead (part-time OK until Tier 2), 1 technical PM. Total calendar: **~30–36 months** to 95–98/100.

---

## Architecture Target State

```mermaid
flowchart TB
    subgraph write [WritePlane]
        Scan[venruk_scan]
        Store[IntelligenceStore]
    end
    subgraph orchestrator [IntelligenceRuntimeOrchestrator]
        IRO[profile_aware_coordinator]
    end
    subgraph read [ReadPlane_Frozen]
        G1[Gen1_Platform]
        G2[Gen2_Fabric]
        G3[Gen3_Learning]
    end
    subgraph trust [TrustFoundation_TF2_to_TF6]
        TF[Identity_RBAC_Audit_Encryption_Tenant]
    end
    subgraph gen45 [Gen4_Gen5]
        G4[Copilot_GA10]
        G5[Autonomous_Governed]
    end
    subgraph surface [ProductSurface]
        CLI[CLI]
        API[REST_MCP]
        GH[GitHub_App]
        IDE[IDE_Extensions]
        SaaS[GA11_Dashboard]
    end
    Scan --> Store
    IRO --> Scan
    Store --> G1 --> G2 --> G3
    TF -.-> Store
    TF -.-> API
    G1 --> G4
    G3 --> G4
    G4 --> G5
    orchestrator --> read
    surface --> orchestrator
```



---

## Phase 0 — Week 1–4: Governance + Correctness Foundation

**Score target:** 74 → 76 | **Enables:** Solo profile credibility

**Why first:** F500 teams will not adopt a platform with dual reachability authority (F6) or split-brain storage (F10). Privacy/audit officers require ADRs before TF code lands.

### Deliverables


| #   | Work item                                | Source                                                                                             | Primary files / areas                                                                                                                               |
| --- | ---------------------------------------- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0.1 | **ADR: IntelligenceRuntimeOrchestrator** | [ENTERPRISE_ARCHITECTURE_ASSESSMENT §5.3](docs/architecture/04-product/ENTERPRISE_ARCHITECTURE_ASSESSMENT.md) | New ADR; composes scan→store→Gen1→Gen2→Gen3                                                                                                         |
| 0.2 | **ADR: DeploymentProfile**               | [PRODUCT_TIER §6](docs/architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md)                              | `venruk.yaml` schema: solo / team / org / enterprise                                                                                                |
| 0.3 | **V1 P0 stabilization**                  | [V1_STABILIZATION_ROADMAP](docs/architecture/04-product/V1_STABILIZATION_ROADMAP.md)                          | P0.1–P0.4: remove legacy reachability in `scan_service.py`; fix ValidationPipeline naming; cap attack paths; retire `ReachabilityEngine` call sites |
| 0.4 | **V1 P0 performance**                    | V1 roadmap                                                                                         | P0.6–P0.7: git memoization, scoped `PythonGraphBuilder`                                                                                             |
| 0.5 | **Security review gate**                 | Internal                                                                                           | Threat model for store write path; document in ADR appendix                                                                                         |


### Exit criteria (Principal Architect + Security sign-off)

- Full test suite green (2400+ tests)
- No post-pipeline severity mutation in ScanService
- Single reachability authority: RiskStage only
- ADRs approved for Orchestrator + DeploymentProfile

### Governance checkpoint

- **Privacy officer:** Review what scan artifacts persist locally (findings, graph, ownership — no new collection)
- **Audit officer:** Confirm V1 schema versioning plan (P1.3) is scheduled for Phase 1

---

## Phase 1 — Month 2–3: Tier 1 — Wire the Nervous System

**Score target:** 76 → **78/100** | **Profiles enabled:** Solo + Team (operable)

**Fixes flaws:** F1, F2, F5, F6 (remaining), F7 partial

### Deliverables


| #   | Work item                              | Details                                                                                                                                                                                                                                                                                              |
| --- | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1 | **Scan → Store wiring**                | After every `ScanService.scan()`, call `FilesystemStore.save_scan()` unless `--no-store`. Auto `store init` on first run. Files: [scan_service.py](src/venruk/app/scan_service.py), [cli/commands/scan.py](src/venruk/cli/commands/scan.py), [store/_filesystem.py](src/venruk/store/_filesystem.py) |
| 1.2 | `**venruk intelligence run`**          | Single command: scan (or load latest) → build `IntelligenceContext` → `EngineeringIntelligencePlatform.analyze()` → `RepositoryMemory.merge_scan()`. Emit unified `PlatformResult` + diagnostics                                                                                                     |
| 1.3 | **IntelligenceRuntimeOrchestrator v1** | Thin module (not Gen6): profile-aware step gating; Gen2/Gen3 no-op with clear message on Solo profile                                                                                                                                                                                                |
| 1.4 | `**DeploymentProfile` in config**      | `venruk.yaml`: profile, enabled_generations, store_path. CLI respects progressive disclosure ([PRODUCT_TIER §7](docs/architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md))                                                                                                                                 |
| 1.5 | **V1 P1 surface intelligence**         | P1.1–P1.4: `ScanResult.metadata` reachability/attack_paths; schema versions on JSON/SARIF/cache; pipeline timings                                                                                                                                                                                    |
| 1.6 | **Scanner registry alignment**         | Fix F7: `k8s` vs `kubernetes`, `iac` vs `terraform` in [pyproject.toml](pyproject.toml) entry points                                                                                                                                                                                                 |
| 1.7 | **PR Intelligence Gate v1**            | Extend `venruk review-pr` / `--block-critical` to use store-backed reachability + Gen1 explain for Team profile                                                                                                                                                                                      |
| 1.8 | **Dashboard → Intelligence Store**     | Start F10 fix: dashboard reads store, not [legacy cache](src/venruk/core/cache.py)                                                                                                                                                                                                                   |


### Twelve pillars progress (Phase 1)


| Pillar                                  | Status after Phase 1           |
| --------------------------------------- | ------------------------------ |
| 1 CI gate                               | Wired (Team)                   |
| 4 Institutional memory                  | Loop closed                    |
| 5–7 Explainability / reasoning / impact | CLI-accessible                 |
| 11 Integrations                         | SARIF + GitHub Action template |


### Exit criteria

- Solo dev runs `venruk intelligence run` once → re-runs analyze without re-scan → memory grows
- `venruk scan --all` runs all 10 scanners without silent skips
- Characterization test: scan→store→load→analyze is deterministic

**Do NOT start:** Gen4, SaaS, RBAC enforcement, new scanners

---

## Phase 2 — Month 4–9: Tier 2 — Enterprise Readiness

**Score target:** 78 → **84/100** | **Profiles enabled:** Team + Organization

**Fixes flaws:** F3, F4, F8, F9 partial, F10, F12

### Workstream A — Trust Foundation (parallel with B)


| #    | TF phase                          | Deliverables                                                                                                                                           | Privacy / audit relevance                  |
| ---- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------ |
| 2A.1 | **TF-2 Foundation Fields**        | `tenant_id`, `engine_version`, `integrity_hash`, `Provenance` on `ScanResult`; `AuditEmitter` + `scan.created` events; `StoreWriter` hash verification | Audit trail begins; integrity for SOC2 CC7 |
| 2A.2 | **TF-3 Identity + RBAC**          | `IdentityContext`, `RBACContext`; enforce at store + future API boundary; OIDC/SSO stub for pilots                                                     | Procurement blocker removed                |
| 2A.3 | **Signed Intelligence Bundle v1** | Export scan + Gen1 reasoning + evidence chain as signed JSON bundle                                                                                    | Auditor-ready artifact                     |


Reference: [TRUST_FOUNDATION §12](docs/architecture/01-core/TRUST_FOUNDATION.md) TF-2, TF-3

### Workstream B — Fleet + Policy + API


| #    | Work item                          | Details                                                                                                           |
| ---- | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 2B.1 | `**venruk fleet register`**        | Git org / manifest import; auto-register repos; calls `fabric.notify_scan_complete()` on intelligence run         |
| 2B.2 | **Policy Engine v1**               | Declarative rules: block reachable CRITICAL; stale scan > N days; domain-scoped policies (Organization profile)   |
| 2B.3 | **Standards Compliance Engine v1** | Map findings → SOC2 / ISO27001 / NIST control IDs; replaces `config_audit` stub (F8)                              |
| 2B.4 | **Integration API v1**             | REST + MCP server: fleet health, findings, capabilities, policy evaluate. Backstage plugin reads capabilities API |
| 2B.5 | **Gen3 scheduled snapshots**       | Cron / GitHub Action: `learning.snapshot_now()`; trends visible in dashboard                                      |
| 2B.6 | **Fleet staleness monitor**        | Gen2 extension: repos not scanned within policy window                                                            |
| 2B.7 | **Recommendation workflow**        | Gen3 outcomes: ADOPTED/IGNORED tracked via Jira/Linear webhook                                                    |


### Workstream C — Product (Organization UX)


| #    | Work item                         | Details                                                                                             |
| ---- | --------------------------------- | --------------------------------------------------------------------------------------------------- |
| 2C.1 | **Web dashboard v1**              | Fleet health, portfolio risk, duplicate capabilities, learning trends — all from Intelligence Store |
| 2C.2 | **GitHub Check integration**      | Native check run from intelligence run; no CLI required in CI                                       |
| 2C.3 | **Complete config_audit scanner** | F8 — compliance profile complete                                                                    |


### Governance checkpoint (end of Phase 2)

- **Privacy officer sign-off:** TF-2 fields, data classification on artifacts, retention policy RFC → implementation plan for TF-4
- **Audit officer sign-off:** Audit event schema, export format, sample SOC2 control mapping demo
- **Security architect:** RBAC penetration test on store boundary; tenant_id cannot leak cross-tenant in API tests

### Exit criteria

- 50-repo pilot: register → nightly intelligence run → fleet dashboard → policy block on stale CRITICAL
- Procurement demo answers 8/10 questions in [ENTERPRISE_ARCHITECTURE_ASSESSMENT §6](docs/architecture/04-product/ENTERPRISE_ARCHITECTURE_ASSESSMENT.md)

---

## Phase 3 — Month 10–15: Gen4 Copilot + Trust TF-4/5 (Partial SaaS Prep)

**Score target:** 84 → **88/100** | **Profiles enabled:** Organization + Enterprise (pilot)

### Workstream D — Gen4 (GA-10A through GA-10D)

Follow [GA10_ARCH_BLUEPRINT §11](docs/architecture/02-generations/GA10_ARCH_BLUEPRINT.md) exactly:


| Epic       | Duration | Deliverable                                                                                                                                              |
| ---------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **GA-10A** | 4 weeks  | `src/venruk/copilot/`: CopilotKernel, ContextBuilder, PromptAssembler, MockProvider — **retire legacy** [copilot.py](src/venruk/cli/commands/copilot.py) |
| **GA-10B** | 4 weeks  | ModelRouter, Anthropic/OpenAI/Local providers, ConversationEngine                                                                                        |
| **GA-10C** | 4 weeks  | Capabilities (search, impact, history, risk), EvidenceResolver — every answer cites PlatformResult                                                       |
| **GA-10D** | 4 weeks  | MCP server, PR integration (evidence-grounded review vs CodeRabbit), ConversationSnapshot → Gen3                                                         |


**Hard rules:** Copilot read-only; never modifies Gen1–3; TF-6 `AIDecisionRecord` on every model call.

### Workstream E — Trust for SaaS


| #    | TF phase                              | Deliverables                                                                    |
| ---- | ------------------------------------- | ------------------------------------------------------------------------------- |
| 3E.1 | **TF-4 Encryption**                   | Envelope encryption at rest; `purge_scan()` GDPR erasure; retention lifecycle   |
| 3E.2 | **TF-5 Multi-tenancy design + pilot** | `TenantContext`, `TenantIsolationGuard`; PostgreSQL store backend for SaaS; RLS |
| 3E.3 | **TF-5 ComplianceReporter**           | SOC2 / ISO27001 evidence package generator                                      |


### Exit criteria

- Copilot answers org questions with citations; says "no evidence" when intelligence missing
- Air-gapped pilot: LocalModelProvider + Ollama, zero egress
- Two-tenant isolation test passes (no cross-tenant reads)

**Do NOT start:** Gen5 autonomous actions, production multi-tenant SaaS billing

---

## Phase 4 — Month 16–21: Gen5 + GA-11 Cloud SaaS

**Score target:** 88 → **90–92/100** | **Category:** Defines EIP — no commercial equivalent

### Workstream F — Gen5 Autonomous Engineering

**Prerequisite:** Gen4 frozen + GA-10D shipped. Create **GA-11-ARCH blueprint** (Gen5 + SaaS) before coding — currently missing ([GENERATIONS_AND_COMPETITIVE_POSITION.md](docs/architecture/04-product/GENERATIONS_AND_COMPETITIVE_POSITION.md) notes no Gen5 blueprint).


| #    | Work item               | Details                                                                                                                                       |
| ---- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 4F.1 | **GA-11-ARCH RFC**      | Gen5 action model: propose → policy evaluate → human approve → execute → audit; action types: policy fix, scan schedule, consolidation ticket |
| 4F.2 | **AutonomousEngine v1** | Governed actions only; Trust Policy pillar enforces; no file writes without approval                                                          |
| 4F.3 | **Action audit trail**  | Every Gen5 action → TF Audit + AIDecisionRecord                                                                                               |


### Workstream G — GA-11 Cloud SaaS


| #    | Work item                           | Details                                                                 |
| ---- | ----------------------------------- | ----------------------------------------------------------------------- |
| 4G.1 | **Multi-tenant SaaS control plane** | Tenant provisioning, billing hooks, data residency region selection     |
| 4G.2 | **Enterprise SSO**                  | OIDC/SAML production                                                    |
| 4G.3 | **SaaS dashboard**                  | Fleet, copilot, policy admin, compliance dashboard (Enterprise profile) |
| 4G.4 | **Engineering Benchmark (opt-in)**  | Anonymous cross-industry comparison — compound moat data                |
| 4G.5 | **On-prem / air-gapped parity**     | Same codebase, Enterprise profile, local store + Ollama                 |


### Exit criteria

- Gen5 demo: recommend consolidation → human approves → Jira ticket + tracked outcome in Gen3
- SaaS pilot: 3 tenants isolated, SSO, EU region option
- All twelve pillars at minimum viable depth ([PRODUCT_TIER §17](docs/architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md))

---

## Phase 5 — Month 22–27: Full-Stack Parity Layers 1–3

**Architecture:** ✅ Frozen — [PHASE5_ARCH_BLUEPRINT.md](docs/architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md) v1.0.0 (ADR-005, Sprint P5-1)

**Score target:** 90–92 → **93–95/100** | **Goal:** Retire specialist tools in dev workflow

Reference: [PRODUCT_TIER §15.2](docs/architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md) Layers 1–3

### Layer 1 — Specialist Depth Parity


| Domain                  | Benchmark               | Implementation                                                                                     |
| ----------------------- | ----------------------- | -------------------------------------------------------------------------------------------------- |
| Static analysis breadth | SonarQube, Semgrep      | Rule pack expansion; language coverage matrix; CI scan SLA benchmarks                              |
| Dependency / SBOM       | Snyk, FOSSA, Chainguard | SPDX/CycloneDX export; license policy engine; container signing correlation                        |
| Architecture intel      | CAST, CodeScene         | Gen3 UI: technical debt trends, hotspot evolution from Gen1 EvolutionEngine                        |
| Code search             | Sourcegraph             | Symbol/search CLI + API OR official Sourcegraph connector (integrate, don't rebuild index day one) |
| AI code review          | CodeRabbit, Greptile    | Gen4 PR comments grounded in evidence graph — not LLM-only diffs                                   |
| Engineering analytics   | LinearB, DX             | DORA-compatible metrics export from Gen3 outcomes                                                  |


### Layer 2 — Runtime Bridge


| Item                         | Implementation                                                                 |
| ---------------------------- | ------------------------------------------------------------------------------ |
| Datadog / Sentry integration | Link production incidents → attack paths / findings (closes Gen3 outcome loop) |
| CI/CD deploy webhook         | Map release SHA → scan snapshot                                                |
| Optional k8s inventory feed  | Enrich reachability with deployment boundaries                                 |


**Principle:** Integrate APM; do not build APM.

### Layer 3 — Product Surface


| Surface                        | Profile    | Implementation                                  |
| ------------------------------ | ---------- | ----------------------------------------------- |
| VS Code + JetBrains extensions | Solo+      | Inline reachability, explain, impact from store |
| GitHub/GitLab App              | Team+      | Checks, PR comments, merge gate — zero CLI      |
| Web dashboard (full)           | Org+       | Copilot chat, fleet, trends, policy             |
| Exec mobile view               | Enterprise | Portfolio risk summary (optional)               |


### Exit criteria

- RFP matrix: no line item marked "requires separate vendor" for security, catalog, or PR review at Team+ level
- Runtime incident → linked finding demo works with Datadog/Sentry pilot customer

---

## Phase 6 — Month 28–36: Full-Stack Parity Layers 4–6 + Procurement Complete

**Score target:** 93–95 → **95–98/100** | **Goal:** F500 procurement-complete

### Layer 4 — GTM Trust (Venruk-the-vendor)


| Item                         | Owner                         | Timeline                                                                |
| ---------------------------- | ----------------------------- | ----------------------------------------------------------------------- |
| SOC 2 Type II                | Compliance + external auditor | 6–12 month observation period — **start auditor engagement at Phase 4** |
| ISO 27001 / FedRAMP path     | Compliance                    | Phase 6                                                                 |
| 99.9% SLA + 24/7 support     | Ops                           | Phase 6                                                                 |
| 3+ F500 reference customers  | Sales + CS                    | Ongoing from Phase 4 pilots                                             |
| Annual pen test + bug bounty | Security                      | Phase 5 start                                                           |


### Layer 5 — Operational Scale


| Metric               | Gen5 target   | Parity target                 |
| -------------------- | ------------- | ----------------------------- |
| Repos per org        | 500           | 2,000+                        |
| Large monorepo scan  | < 15 min      | < 5 min (incremental < 2 min) |
| Intelligence analyze | < 5 min       | < 1 min incremental           |
| Fleet snapshot       | nightly       | hourly (Enterprise)           |
| Data residency       | single region | EU + US + private cell        |


**Engineering work:** incremental scan cache, parallel fleet analyze, store sharding, worker queue for SaaS.

### Layer 6 — Ecosystem Moat


| Item                      | Details                                                                     |
| ------------------------- | --------------------------------------------------------------------------- |
| Integration marketplace   | Backstage, Jira, PagerDuty, Slack, SIEM connectors certified                |
| Custom rule SDK           | Org-specific reasoning rules (Semgrep-style extensibility for intelligence) |
| Partner channel           | SI/security consultancies deploy Venruk                                     |
| Outcome benchmark dataset | "Repos like yours improved X% after Y" — opt-in anonymized                  |


### Final governance gate (95–98 sign-off)

- **Privacy officer:** GDPR erasure tested at scale; DPA template; EU data residency verified
- **Audit officer:** SOC2 Type II report; signed bundle accepted by pilot auditor
- **CISO:** Pen test remediated; Gen5 action policy reviewed
- **Procurement:** RFP scorecard 95%+ vs retired specialist stack

---

## Parallel Workstream Summary (Who Does What)

```mermaid
gantt
    title Venruk Execution Timeline
    dateFormat YYYY-MM
    section Foundation
    Phase0_V1_P0           :2026-06, 1M
    Phase1_Tier1_Wiring    :2026-07, 2M
    section Enterprise
    Phase2_Trust_Fleet     :2026-09, 6M
    section Gen45_SaaS
    Phase3_Gen4_Trust45    :2027-03, 6M
    Phase4_Gen5_GA11       :2027-09, 6M
    section Parity
    Phase5_Layers123       :2028-03, 6M
    Phase6_Layers456       :2028-09, 8M
```




| Workstream              | Phases | Lead skill              |
| ----------------------- | ------ | ----------------------- |
| Platform / Orchestrator | 0–1    | Backend platform        |
| V1 Stabilization        | 0–1    | Backend                 |
| Trust Foundation        | 2–4, 6 | Security + backend      |
| Fleet / Policy / API    | 2      | Backend + integrations  |
| Dashboard / GitHub App  | 2, 5   | Frontend + integrations |
| Gen4 Copilot            | 3      | AI platform             |
| Gen5 + SaaS             | 4      | Platform + infra        |
| Specialist parity       | 5      | Backend + scanners      |
| GTM / compliance        | 4–6    | Compliance + ops        |


---

## Score Progression (mapped to execution)


| Phase | Months | Score     | Buyer can…                                       |
| ----- | ------ | --------- | ------------------------------------------------ |
| 0     | 1      | 76        | Trust scan output correctness                    |
| 1     | 2–3    | **78**    | Run one repo intelligence loop daily             |
| 2     | 4–9    | **84**    | Run 50-repo fleet with policy + audit export     |
| 3     | 10–15  | **88**    | Ask org questions via evidence copilot           |
| 4     | 16–21  | **90–92** | Deploy SaaS/autonomous with governance           |
| 5     | 22–27  | **93–95** | Replace Sonar + CodeRabbit + partial Sourcegraph |
| 6     | 28–36  | **95–98** | Retire specialist stack; pass F500 procurement   |


---

## Explicit "Do Not Do" List (Principal Architect)

1. Gen6 or new intelligence generation before Phase 1 exit criteria met
2. Gen5 before Gen4 frozen
3. Multi-tenant SaaS before TF-3 RBAC + TF-5 isolation tests pass
4. LLM inside ReasoningEngine / CorrelationEngine
5. Fork backend into "Venruk Lite" vs "Venruk Enterprise"
6. Rebuild Datadog, Sourcegraph index, or Backstage from scratch
7. Keep legacy copilot alongside GA-10 — migrate, then delete

---

## First 2 Weeks (Start Tomorrow)


| Day   | Action                                                                          |
| ----- | ------------------------------------------------------------------------------- |
| 1–2   | Draft ADR: IntelligenceRuntimeOrchestrator + DeploymentProfile                  |
| 3–5   | V1 P0.1 + P0.2: remove legacy reachability; rename ValidationPipeline collision |
| 6–8   | V1 P0.3 + P0.4: retire ReachabilityEngine sites; cap attack paths               |
| 9–10  | Begin 1.1: `save_scan()` hook in ScanService behind `--persist` flag            |
| 11–12 | Privacy + security review of ADRs                                               |
| 13–14 | Integration test skeleton: scan → store → load → analyze                        |


**Week 3–4:** Complete V1 P0/P1; ship `venruk intelligence run` alpha internally.

---

## Document References (source of truth)


| Document                                                                                             | Role in this plan                           |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| [PRODUCT_TIER_AND_ACCESS_MODEL.md](docs/architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md)               | Profiles, 12 pillars, parity layers, scores |
| [ENTERPRISE_ARCHITECTURE_ASSESSMENT.md](docs/architecture/04-product/ENTERPRISE_ARCHITECTURE_ASSESSMENT.md)     | Flaws F1–F12, Tier 1–3 initiatives          |
| [V1_STABILIZATION_ROADMAP.md](docs/architecture/04-product/V1_STABILIZATION_ROADMAP.md)                         | Phase 0 correctness                         |
| [TRUST_FOUNDATION.md](docs/architecture/01-core/TRUST_FOUNDATION.md)                                         | TF-2 through TF-6 sequence                  |
| [GA10_ARCH_BLUEPRINT.md](docs/architecture/02-generations/GA10_ARCH_BLUEPRINT.md)                                   | Gen4 GA-10A–D                               |
| [GENERATIONS_AND_COMPETITIVE_POSITION.md](docs/architecture/04-product/GENERATIONS_AND_COMPETITIVE_POSITION.md) | Write/read plane, generation freeze rules   |
| [PHASE5_6_WIRING_PLANS_INDEX.md](docs/architecture/03-integration/PHASE5_6_WIRING_PLANS_INDEX.md) | Phase 5–6 + Gen1–3 wiring sprint plans |
| [PHASE5_ARCH_BLUEPRINT.md](docs/architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md) | Phase 5 frozen architecture (Layers 1–3) |


**Recommended next artifact (planning only):** Create `docs/architecture/02-generations/GA11_ARCH_BLUEPRINT.md` (Gen5 + SaaS) at start of Phase 3 — before Gen5 coding begins.
