# PHASE5-ARCH v1.0 — Full-Stack Parity Layers 1–3 (FROZEN)

**Version:** 1.0.0  
**Status:** ✅ **Architecture Frozen** — Sprint P5-1 (2026-06-27)  
**Governs:** Epics P5-E1 through P5-E8 (Phase 5 only; Phase 6 out of scope)  
**Depends on:** Platform Core v1, Gen1–Gen4 (all frozen), Platform Integration Sprint v1.0  
**ADR:** [ADR-005](../../../adr/ADR-005-phase5-parity-architecture-freeze.md)  
**Sprint plan:** [PHASE5_SPRINT_PLAN.md](../PHASE5_SPRINT_PLAN.md)

> **No Phase 5 feature implementation in this document.** Architecture and composition contracts only. Implementation follows GDL per sprint P5-2 through P5-13.

---

## Executive Summary

Phase 5 adds **Parity Layers 1–3** — specialist depth, runtime bridge, and product surfaces — **without redesigning any frozen generation**. All capability is delivered through **composition** atop:

- `IntelligenceRuntimeOrchestrator` (scan → store → Gen1 → Gen2 → Gen3)
- `IntelligenceStore` (single persistence plane)
- Gen4 Copilot (evidence-grounded presentation)
- Trust Foundation (identity, audit, RBAC, purge)

Phase 5 is **not Generation 6**. It is a **parity composition layer** owned primarily by `integrations/`, `apps/`, `dashboard/`, and scanner extensions — never by `intelligence/`, `fabric/`, `learning/`, or `copilot/` engine internals.

**Score target:** 90–92 → **93–95/100** (procurement-credible Team+ / Organization+ daily workflow).

---

## 1. Architectural Goals

| ID | Goal | Success measure |
|---|---|---|
| G1 | Retire daily-use specialist tools (SonarQube-class gate, Snyk-class SBOM, CodeRabbit-class PR review) at Team+ | RFP matrix: no separate vendor for security catalog + PR review |
| G2 | Close design-time ↔ production-time loop without building APM | Datadog/Sentry incident → correlated finding demo |
| G3 | Zero-CLI CI path for Team+ | GitHub/GitLab Check Run without local `venruk` |
| G4 | Store-only product surfaces — no split-brain cache | Dashboard, App, IDE read `IntelligenceStore` only |
| G5 | Evidence-grounded AI everywhere | Every PR comment cites `PlatformResult` / finding IDs |
| G6 | Profile-gated activation | `DeploymentProfile` controls Layer 1–3 feature exposure |
| G7 | Permanent extension without engine redesign | Marketplace connectors plug into registries, not engines |

---

## 2. Scope

### In scope (Phase 5)

| Layer | Epics | Summary |
|---|---|---|
| **Layer 1** | P5-E1, P5-E2, P5-E3 | Static analysis depth, SBOM, arch intel UI, search connector, AI review, DORA export |
| **Layer 2** | P5-E4 | Runtime bridge (Datadog, Sentry, deploy webhook, optional k8s feed) |
| **Layer 3** | P5-E5, P5-E6, P5-E7 | GitHub/GitLab App, full dashboard, IDE (MCP-first → VS Code v0.1) |
| **Certification** | P5-E8 | RC certification, diagrams, gap matrix updates |

### Out of scope (Phase 6+)

- SOC 2 Type II observation completion, F500 reference logos, pen test closure (process gates — parallel track)
- 2000-repo / sub-5min fleet scale proof (Phase 6 Layer 5)
- Production billing + multi-tenant SaaS hardening beyond App prerequisites (Phase 4 completion)
- Marketplace GA, partner channel, custom rule SDK marketplace (Phase 6 Layer 6)
- Gen5 AutonomousEngine expansion beyond existing pilot wiring

### Frozen — never modify in Phase 5

| Package | Rule |
|---|---|
| `src/venruk/intelligence/` | Gen1 — public API calls only |
| `src/venruk/fabric/` | Gen2 — public API calls only |
| `src/venruk/learning/` | Gen3 — public API calls only |
| `src/venruk/copilot/` engines | Gen4 — capabilities/skills extend via registry only |
| `src/venruk/platform/` | Platform Core — ADR required for contract change |
| Platform Integration wiring | W-E1–W-E6 paths — extend, do not duplicate persist/orchestrate |

---

## 3. Layer 1 Architecture — Specialist Depth Parity

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 1 Surfaces (Phase 5 owned)                                         │
│   venruk sbom │ venruk search │ dashboard panels │ PR review │ DORA API │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 1 Composition (Phase 5 owned)                                      │
│   scanners/* (rule packs) │ sbom/ │ search/ │ analytics/dora/           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ FROZEN — Intelligence consumption                                        │
│   ScanPipeline → IntelligenceStore → Gen1 PlatformResult               │
│   → Gen3 trends/outcomes (read) → Gen4 EvidenceResolver                  │
└─────────────────────────────────────────────────────────────────────────┘
```

### P5-E1 — Static analysis + SBOM

| Component | Owner package | Responsibility |
|---|---|---|
| Rule pack registry | `scanners/sast/rules/` | Semgrep-class rule breadth; CC-* namespace preserved |
| Language matrix | `scanners/` per-language modules | Coverage tracked in [LANGUAGE_COVERAGE_MATRIX.md](foundation/LANGUAGE_COVERAGE_MATRIX.md) |
| SBOM export | `sbom/` (new) | SPDX 2.3 + CycloneDX 1.5 from store scan artifacts |
| License policy | `policy/` (extend) | Evaluate SBOM against org policy — no duplicate store |
| Container correlation | `integrations/supply_chain/` (new) | Link image digest → scan snapshot ID |

**Principle:** Expand scanners and export from store — never duplicate finding persistence.

### P5-E2 — Architecture intel UI + code search

| Component | Owner | Responsibility |
|---|---|---|
| Debt trends panel | `dashboard/` | Read Gen1 `EvolutionEngine` via orchestrator public path |
| Hotspot evolution | `dashboard/` + Gen3 snapshot diff | Visualization only |
| Search connector v1 | `integrations/sourcegraph/` (new) | Official API connector — **integrate, don't rebuild index** |
| Search CLI fallback | `search/` (new, thin) | Offline symbol grep for solo profile when connector unavailable |

### P5-E3 — AI code review + DORA export

| Component | Owner | Responsibility |
|---|---|---|
| PR evidence review | `copilot/integrations/github.py` (extend) | Gen4 `review-pr --ai` → Check comment renderer |
| Recommendation workflow | `integrations/outcomes.py` (extend) | Gen3 outcome → Gen5 propose path (existing wiring) |
| DORA export | `analytics/dora/` (new) | JSON/CSV from Gen3 outcome metrics — read-only |

---

## 4. Layer 2 Architecture — Runtime Bridge

```
Production Incident (Datadog/Sentry)
        │
        ▼
Webhook Receiver (integrations/webhooks/)
        │
        ▼
RuntimeBridge.correlate_incident()     ← extend stub, do not fork
        │
        ├── Load latest scan from IntelligenceStore
        ├── Match stack trace → finding locations
        ├── Match service → attack path entrypoints
        └── Emit OutcomeRecord → Gen3 public API
        │
        ▼
Deploy Webhook (CI/CD)
        │
        └── Map release SHA → scan snapshot ID (store index)
```

| Component | Package | Trust boundary |
|---|---|---|
| `RuntimeBridge` | `integrations/runtime_bridge.py` | Inbound webhook auth (HMAC); no outbound credential storage in repo |
| Datadog adapter | `integrations/datadog/` | Read-only incident payload normalization |
| Sentry adapter | `integrations/sentry/` | Same |
| Deploy linker | `integrations/deploy/` | Validates CI token; writes deploy→scan link to store metadata only |
| K8s inventory feed | `integrations/k8s_inventory/` | Optional file/webhook import — enriches reachability context, not Gen1 engine |

**Principle:** Integrate APM; do not build APM. All correlations write **metadata links** and **outcomes** — not new intelligence engines.

---

## 5. Layer 3 Architecture — Product Surface

```
Developer Surfaces
├── GitHub/GitLab App (apps/github/, apps/gitlab/)
├── Web Dashboard (dashboard/) — Org+
├── MCP Server (existing) — Solo+
├── VS Code / JetBrains (external repos, MCP-first)
└── REST API (api/server.py) — parity for IDE clients
        │
        ▼
IntelligenceRuntimeOrchestrator.run()
        │
        ▼
IntelligenceStore (single read/write plane for scans)
```

### P5-E5 — GitHub/GitLab App

| Stage | Contract |
|---|---|
| Install | OAuth App / GitHub App manifest; org-scoped token |
| Repository connect | Webhook registration per repo; store `installation_id` |
| Check Run | `POST /check-runs` → orchestrator scan on PR head SHA |
| Policy gate | `PolicyEngine.evaluate()` on store-loaded findings |
| Merge decision | GitHub required check; GitLab MR approval rule |
| Dashboard visibility | Fleet + PR status via `/api/fleet`, `/api/scans` |
| Audit trail | TF audit JSONL + `CopilotExecution` for AI comments |

### P5-E6 — Full web dashboard

| Panel | Data source | Profile |
|---|---|---|
| Fleet health | Gen2 `fabric.summary()` | Team+ |
| Copilot chat | Gen4 Dashboard integration contract | Org+ |
| Trends / compliance | Gen3 + `ComplianceReporter` | Org+ |
| Policy admin | `PolicyEngine` + store | Org+ |

**Mandatory:** Retire legacy `.venruk/cache.json` read path — store-only (extends W-E2).

### P5-E7 — IDE extensions

| Phase | Approach |
|---|---|
| P5-9 | MCP tool expansion: `explain`, `impact`, `reachability` |
| P5-9 | REST `/explain`, `/impact` parity |
| P5-10 | VS Code v0.1 separate repo; JetBrains follows validation |

---

## 6. Component Diagram

```mermaid
flowchart TB
    subgraph frozen [Frozen Generations]
        Store[IntelligenceStore]
        G1[Gen1 Platform]
        G2[Gen2 Fabric]
        G3[Gen3 Learning]
        G4[Gen4 Copilot]
        Orch[IntelligenceRuntimeOrchestrator]
    end

    subgraph L1 [Layer 1 Phase 5]
        Scanners[Scanner Rule Packs]
        SBOM[sbom export]
        Search[search connector]
        DORA[dora export]
    end

    subgraph L2 [Layer 2 Phase 5]
        RB[RuntimeBridge]
        DD[Datadog adapter]
        SE[Sentry adapter]
        DEP[Deploy linker]
    end

    subgraph L3 [Layer 3 Phase 5]
        GH[GitHub App]
        GL[GitLab App]
        DASH[Dashboard v2]
        MCP[MCP + REST]
        IDE[IDE clients]
    end

    GH --> Orch
    GL --> Orch
    DASH --> Store
    MCP --> Orch
    IDE --> MCP
    Scanners --> Store
    SBOM --> Store
    Search --> G1
    DORA --> G3
    DD --> RB
    SE --> RB
    DEP --> Store
    RB --> Store
    RB --> G3
    Orch --> Store --> G1 --> G2 --> G3
    G4 --> G1
    G4 --> G3
```

---

## 7. Runtime Diagram — GitHub App PR Gate

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant GH as GitHub
    participant App as Venruk GitHub App
    participant Orch as Orchestrator
    participant Store as IntelligenceStore
    participant G1 as Gen1
    participant Pol as PolicyEngine
    participant G4 as Gen4 Copilot

    Dev->>GH: Open PR
    GH->>App: pull_request webhook
    App->>Orch: run(scan=true, persist=true, sha=HEAD)
    Orch->>Store: save_scan
    Orch->>G1: analyze()
    G1-->>App: PlatformResult
    App->>Pol: evaluate(findings)
    Pol-->>App: pass | block
    App->>GH: Create Check Run
    opt AI review enabled
        App->>G4: review_pr(evidence=PlatformResult)
        G4-->>App: PR comments with citations
        App->>GH: Post review comments
    end
    Dev->>GH: Merge (if check passed)
```

---

## 8. Public API Contracts

### 8.1 CLI (new commands — Phase 5)

| Command | Epic | Contract |
|---|---|---|
| `venruk sbom export [--format spdx\|cyclonedx]` | P5-E1 | Reads store; stdout or `--output` |
| `venruk search <query>` | P5-E2 | Delegates to connector or local fallback |
| `venruk analytics dora export` | P5-E3 | Gen3 outcomes → DORA JSON/CSV |
| `venruk runtime correlate` | P5-E4 | Manual incident JSON → correlation report |

### 8.2 REST API (extends `api/server.py`)

| Endpoint | Method | Epic | Auth |
|---|---|---|---|
| `/api/v1/scans/{id}/sbom` | GET | P5-E1 | RBAC read (W-E6) |
| `/api/v1/search` | GET | P5-E2 | RBAC read |
| `/api/v1/analytics/dora` | GET | P5-E3 | Org+ RBAC |
| `/api/v1/webhooks/datadog` | POST | P5-E4 | HMAC signature |
| `/api/v1/webhooks/sentry` | POST | P5-E4 | HMAC signature |
| `/api/v1/webhooks/deploy` | POST | P5-E4 | CI token |
| `/api/v1/github/webhook` | POST | P5-E5 | GitHub signature |
| `/api/v1/explain/{finding_id}` | GET | P5-E7 | RBAC read |
| `/api/v1/impact/{symbol}` | GET | P5-E7 | RBAC read |

### 8.3 GitHub App events (inbound)

| Event | Action |
|---|---|
| `pull_request` opened/synchronize | Trigger Check Run pipeline |
| `check_run.rerequested` | Re-run orchestrator |
| `installation` created/deleted | Register org + RBAC scope |

### 8.4 MCP tools (extends existing server)

| Tool | Epic | Returns |
|---|---|---|
| `venruk_explain_finding` | P5-E7 | Evidence-grounded explanation |
| `venruk_impact_analysis` | P5-E7 | Gen1 impact simulation summary |
| `venruk_reachability_hint` | P5-E7 | Attack path summary for file:line |

---

## 9. Integration Boundaries

| Boundary | Venruk owns | Partner owns | Integration style |
|---|---|---|---|
| Static rules | Rule packs, CC-* IDs | — | In-repo |
| SBOM | Export from store | FOSSA/Snyk optional ingest | Export-first |
| Code search | Connector + CLI fallback | Sourcegraph index | REST/GraphQL API |
| APM | Correlation + outcome link | Datadog/Sentry data | Webhooks |
| VCS | Check Runs, PR comments | GitHub/GitLab | Official Apps API |
| IDE | MCP + REST | Editor UI | External extension repos |
| Identity | TF-2 identity binding | IdP (OIDC) | Existing SSO pilot |

**Forbidden:** Embedding partner SDK logic inside Gen1–Gen3 engines.

---

## 10. Trust Boundaries

| Boundary | Control | Reference |
|---|---|---|
| Store read | RBAC via `FilesystemStore.bind_identity()` / PostgreSQL RLS | W-E6, TF-5 |
| Store write | Orchestrator single persist path only | W-E1 |
| Webhook ingress | HMAC validation, rate limit, audit log | TF-3 |
| AI PR comments | `CopilotExecution` + evidence citations | TF-6, ADR-004 |
| Cross-tenant App | Installation-scoped tokens; no cross-org store path | TF-5 |
| Runtime data | Incident payloads not retained raw > policy TTL | TF-4 purge |
| GitHub App secrets | Environment / SaaS vault — never in repo | TF-2 |

Trust propagates: **identity → store RBAC → orchestrator → Gen4 audit record → dashboard/API**.

---

## 11. Performance Budgets

Contractual budgets — see [PHASE5_PERFORMANCE_BUDGETS.md](PHASE5_PERFORMANCE_BUDGETS.md).

Summary:

| Operation | Team+ target | Enterprise stretch |
|---|---|---|
| Quick scan (small repo ≤50 files) | ≤ 30s | ≤ 15s |
| Full scan (medium repo ≤5k files) | ≤ 5 min | ≤ 3 min |
| Monorepo scan (≤50k files) | ≤ 15 min | ≤ 10 min |
| GitHub Check Run (scan + gate) | ≤ 6 min p95 | ≤ 4 min p95 |
| Dashboard initial load | ≤ 2s | ≤ 1s |
| Search query (connector) | ≤ 3s p95 | ≤ 1s p95 |
| Copilot PR review comment | ≤ 45s p95 | ≤ 30s p95 |
| Runtime correlation | ≤ 5s | ≤ 2s |
| Memory per scan worker | ≤ 4 GB | ≤ 8 GB hard cap |

Enforced by: [CI Scan SLA Benchmark Harness](../../../../tests/benchmarks/phase5/README.md).

---

## 12. Security Boundaries

| Area | Requirement |
|---|---|
| GitHub App | Least-privilege permissions; content read + checks write only |
| Webhooks | Reject unsigned; idempotent processing; replay window 5 min |
| SBOM export | No secret leakage in dependency metadata |
| Search connector | Query logging excludes source code content by default |
| IDE MCP | Localhost bind default; auth token for remote |
| Pen test scope | API RBAC, store isolation, copilot prompt injection (Sprint P5-6+) |

---

## 13. Marketplace Boundaries (Phase 5 prep only)

Phase 5 **prepares** marketplace extensibility; GA is Phase 6.

| Extension type | Registry | Phase 5 deliverable |
|---|---|---|
| Scanner plugins | `venruk.plugins` entry points | Registry expansion plan |
| Copilot skills | Gen4 `SkillRegistry` | Document extension contract |
| Connectors | `integrations/registry.py` (new) | Datadog, Sentry, Sourcegraph stubs |
| Backstage plugin | Deferred Phase 6 | API stability commitment only |

**Rule:** Marketplace connectors call **public APIs only** — same rule as Gen1–Gen3 wiring guide.

---

## 14. Extension Points

| Extension point | Location | Phase 5 usage |
|---|---|---|
| Scanner plugins | `pyproject.toml` `[project.entry-points."venruk.plugins"]` | New rule packs |
| Copilot capabilities | `copilot/capabilities/` | PR review, history (existing) |
| Copilot skills | `SkillRegistry` | Enterprise skill packs (document) |
| Integration adapters | `integrations/*` | Runtime, search, VCS |
| Policy rules | `policy/` | License + merge gate policies |
| Webhook receivers | `api/webhooks/` | Datadog, Sentry, deploy, GitHub |

---

## 15. Dependency Graph

```mermaid
flowchart LR
    BP[PHASE5_ARCH_BLUEPRINT]
    E1[P5-E1 Static+SBOM]
    E2[P5-E2 Arch+Search]
    E3[P5-E3 AI+DORA]
    E4[P5-E4 Runtime]
    E5[P5-E5 GitHub App]
    E6[P5-E6 Dashboard]
    E7[P5-E7 IDE]
    RC[P5-E8 RC]

    BP --> E1 & E4
    E1 --> E3
    E2 --> E6
    E3 --> E5
    E4 --> E6
    E5 --> RC
    E6 --> RC
    E7 --> RC
    W123[Platform Integration v1] --> E5 & E6
    G4[Gen4 frozen] --> E3 & E7
```

**Hard dependencies:**

- P5-E5 requires W-E1 (persist), W-E6 (RBAC), Phase 4 JWKS for multi-tenant SaaS App
- P5-E6 requires W-E2 (store-only dashboard)
- P5-E3 requires Gen4 frozen

---

## 16. Package Ownership

| Package / directory | Owner team | Phase 5 role |
|---|---|---|
| `src/venruk/scanners/` | Backend | Rule packs, SLA |
| `src/venruk/sbom/` | Backend | New — SBOM export |
| `src/venruk/search/` | Backend | New — thin search |
| `src/venruk/analytics/` | Backend | New — DORA export |
| `src/venruk/integrations/` | Integrations | Runtime, webhooks, connectors |
| `src/venruk/apps/github/` | Integrations | New — GitHub App |
| `src/venruk/apps/gitlab/` | Integrations | New — GitLab stub |
| `src/venruk/dashboard/` | Frontend | Full dashboard v2 |
| `src/venruk/api/` | Platform | REST + webhook routes |
| `src/venruk/cli/commands/` | Platform | New CLI commands |
| `tests/benchmarks/phase5/` | Platform | SLA harness |

**Frozen ownership — no Phase 5 feature code:**

`intelligence/`, `fabric/`, `learning/`, `copilot/kernel`, `copilot/planner`, `store/_writer` internals.

---

## 17. Future Compatibility

| Future need | Phase 5 design enabler |
|---|---|
| Phase 6 scale (2000 repos) | Store index + Check Run async queue hook points documented |
| Marketplace GA | `integrations/registry.py` + public API stability |
| Gen5 expansion | Outcome webhooks (W-E4) already wired |
| Multi-region SaaS | Webhook + App handlers stateless; store backend abstracted |
| Custom rule SDK | Scanner plugin entry points + CC-* namespace policy |

---

## 18. Risks

| Risk | Mitigation | Owner |
|---|---|---|
| GitHub App review delay | Self-hosted Check Run first; early registration Sprint P5-6 | Integrations |
| Sourcegraph vs build index | Default connector; local fallback solo only | Backend |
| IDE marketplace pause | MCP-first; extensions in separate repos | Integrations |
| Pen test findings block App GA | Parallel engagement Sprint P5-1; remediate P5-11 | Security |
| Rule pack scope creep | RFC-governed expansion; language matrix gates | Backend |
| Performance regression | SLA harness in CI; budgets contractual | Platform |

---

## 19. ADR References

| ADR | Relevance |
|---|---|
| [ADR-001](../../../adr/G1CERT_FOUNDATION_CERTIFICATION.md) | Platform Core |
| [ADR-002](../../../adr/ADR-002-intelligence-runtime-orchestrator.md) | Orchestrator — all surfaces must use |
| [ADR-003](../../../adr/ADR-003-deployment-profile.md) | Profile gates Layer 1–3 |
| [ADR-004](../../../adr/ADR-004-generation4-copilot-architecture-freeze.md) | Gen4 evidence for PR review |
| [ADR-005](../../../adr/ADR-005-phase5-parity-architecture-freeze.md) | **This blueprint freeze** |

---

## 20. Related Documents

| Document | Role |
|---|---|
| [PHASE5_PRODUCT_ACCEPTANCE_CRITERIA.md](PHASE5_PRODUCT_ACCEPTANCE_CRITERIA.md) | Epic acceptance |
| [PHASE5_COMPETITIVE_BENCHMARK_MATRIX.md](PHASE5_COMPETITIVE_BENCHMARK_MATRIX.md) | Competitor parity |
| [PHASE5_PERFORMANCE_BUDGETS.md](PHASE5_PERFORMANCE_BUDGETS.md) | Contractual budgets |
| [PHASE5_DOGFOODING_PLAN.md](PHASE5_DOGFOODING_PLAN.md) | Continuous validation |
| [PHASE5_VALIDATION_PLAN.md](../../../validation/PHASE5_VALIDATION_PLAN.md) | Repo validation |
| [foundation/](foundation/) | P5-1 RFCs and matrices |

---

## Freeze Sign-Off

| Field | Value |
|---|---|
| **Blueprint version** | v1.0.0 |
| **Sprint** | P5-1 |
| **Date** | 2026-06-27 |
| **Gap audit RC1** | 0 |
| **Architecture RC** | PASS — 96/100 |
| **Recommendation** | ✅ Permanently freeze; P5-2 may begin |

*Principal Platform Architect — Phase 5 Architecture Frozen*
