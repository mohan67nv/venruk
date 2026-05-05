You're right to call that out. For a platform like Venruk, **89 RC1 architectural omissions** is not a minor gap — it means the blueprint promised a full enterprise copilot stack and we had roughly half the frozen contract wired. The reject-first audit caught it; going forward, **every sprint starts with a blueprint gap audit against frozen architecture**, and nothing gets labeled “frozen” until the omission list is empty and RC-certified.

Below is a **plan-only report** — no implementation, no refactoring.

---

# Venruk Plan Report — Post Gen4 RC Certification

**Date:** 2026-06-26  
**Current product score (est.):** ~85/100  
**Roadmap completion (est.):** ~60%  
**References:** [venruk_master_plan.md](docs/architecture/00-platform/PLATFORM_ROADMAP.md), [BUILD_STATUS_GAP_MATRIX.md](docs/architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md), [GEN1_3_WIRING_REVIEW.md](docs/architecture/03-integration/GEN1_3_WIRING_REVIEW.md)

---

## 1. What we changed (Phases 0–4 + Gen4 RC sprint)

### Phases 0–2 — Nervous system + enterprise base
- IntelligenceRuntimeOrchestrator, DeploymentProfile, store wiring, trust CLI, fleet registry, MCP, dashboard sync, policy engine, compliance export
- ADRs: Orchestrator (ADR-002), DeploymentProfile (ADR-003)

### Phase 3 — Gen4 + trust (now RC-certified)
**First pass (incomplete):** CopilotKernel spike, partial pipeline, premature “frozen” docs  
**Reject-first audit:** 89 RC1 omissions  
**Resolution sprint:** Full GA-10 v2.0 alignment

| Area | What was added/fixed |
|---|---|
| Pipeline | Planner → Context → Skills → Prompt → Router → Composer → Execution; ToolRegistry MCP wiring; AuditEmitter |
| Registries | 10/10 capabilities, architecture skill pack, lifecycle/deps APIs |
| Trust | ConversationPolicy (10 domains), CopilotExecution frozen fields, Gen3 timeline feed |
| Surfaces | PR copilot (PR_COMMENT), GitHub/GitLab/IDE/Dashboard/CLI integrations |
| Providers | Mock, DeepSeek, GLM, Google, Anthropic, Mistral, OpenAI, Local |
| Tests | 26 Gen4 unit tests + architectural completeness gate |

**Certification:** [G4_RC_CERTIFICATION_REPORT.md](docs/architecture/02-generations/gen4/G4_RC_CERTIFICATION_REPORT.md) — **RC1 PASS (98/100)**  
**Freeze:** ADR-004 + [G4_FREEZE_SIGNOFF.md](docs/architecture/02-generations/gen4/G4_FREEZE_SIGNOFF.md)

### Phase 4 — Gen5 + SaaS (pilot level)
- AutonomousEngine (propose → approve → execute + audit)
- Jira connector (dry-run + live REST)
- SSO OIDC pilot (`validate_oidc_login`)
- SaaS control plane (provision, configure-sso, benchmark)

### Documentation / architecture artifacts
- Versioned diagrams: v1 → v2 → v2b → v3 → v4 (`docs/images/`)
- Gap matrix, Gen1–3 wiring review, must-pause roadmap for non-code items

---

## 2. What is still missing (high level)

| Phase | Completion | Biggest gaps |
|---:|---:|---|
| 0 | ~80% | Full CI sign-off on 2400+ test suite |
| 1 | ~88% | ScanService-level direct persist (not only CLI) |
| 2 | ~62% | GitHub Check App, recommendation workflow, store RBAC at read |
| 3 | ~92% / **FROZEN** | GitHub Check UI (Phase 5 surface) |
| 4 | ~68% | Production billing, live IdP JWKS, full SSO |
| 5 | ~8% | Almost everything — see below |
| 6 | ~3% | SOC2 observation, scale proof, marketplace signing |

**Deferred by design (blueprint Part 20):** streaming ResponseComposer, marketplace crypto signing, multi-agent sub-planners, IDE extension repos (Phase 5 product surface).

---

## 3. Phase 5+ plan — what we will implement

**North star (unchanged):** F500 buyer can retire SonarQube + Sourcegraph + Backstage + LinearB + CodeRabbit fragments and operate on Venruk alone.  
**Score target:** 90–92 → **93–95** (Phase 5) → **95–98** (Phase 6)

### Phase 5 — Months 22–27: Parity Layers 1–3  
*Goal: retire specialist tools in the daily dev workflow*

#### Layer 1 — Specialist depth parity (~SonarQube / Semgrep class)

| Workstream | What we implement | Touches Gen1–3? |
|---|---|---|
| Static analysis breadth | Rule pack expansion, language coverage matrix, CI scan SLA benchmarks | No — scanners/orchestrator only |
| Dependency / SBOM | SPDX/CycloneDX export, license policy engine, container signing correlation | No — store + policy boundary |
| Architecture intel UI | Technical debt trends, hotspot evolution from Gen1 EvolutionEngine via Gen3 | **Read-only** Gen1/Gen3 APIs |
| Code search | Symbol/search CLI + API, or Sourcegraph connector (integrate, don’t rebuild index day one) | Gen1 search capability boundary |
| AI code review | Gen4 PR comments grounded in evidence graph (already started; extend to GitHub App) | Gen4 + store |
| Engineering analytics | DORA-compatible metrics export from Gen3 outcomes | Gen3 public API only |

#### Layer 2 — Runtime bridge (Datadog / Sentry)

| Workstream | What we implement |
|---|---|
| APM integration | Link production incidents → attack paths / findings |
| CI/CD deploy webhook | Map release SHA → scan snapshot |
| Optional k8s inventory | Enrich reachability with deployment boundaries |

**Principle:** Integrate APM — do not build APM. Closes Gen3 outcome loop.

#### Layer 3 — Product surface (biggest Phase 5 engineering)

| Surface | Profile | What we implement |
|---|---|---|
| VS Code + JetBrains extensions | Solo+ | Inline reachability, explain, impact from store via MCP/IDE_OBJECT |
| GitHub / GitLab App | Team+ | Checks, PR comments, merge gate — zero CLI required |
| Web dashboard (full) | Org+ | Copilot chat, fleet view, trends, policy |
| Exec mobile view | Enterprise | Portfolio risk summary (optional) |

**Phase 5 exit criteria (from master plan):**
- RFP matrix: no line item marked “requires separate vendor” for security, catalog, or PR review at Team+ level
- Runtime incident → linked finding demo with Datadog/Sentry pilot customer

**Must-pause note:** IDE marketplace release review and pen test start are parallel tracks — see [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](docs/architecture/00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md).

---

### Phase 6 — Months 28–36: Parity Layers 4–6 + procurement complete  
*Goal: 95–98/100 F500 procurement-ready*

#### Layer 4 — GTM trust (mostly non-code)

| Item | Owner | Engineering enablement |
|---|---|---|
| SOC 2 Type II | Compliance + auditor | Controls already partially in trust layer; observation period 6–12 months |
| ISO 27001 / FedRAMP path | Compliance | Control mapping via ComplianceReporter |
| 3+ F500 reference customers | Sales | Design partners from Phase 4 pilots |
| Annual pen test + bug bounty | Security | Start Phase 5; ADR-002 threat model |

#### Layer 5 — Operational scale

| Metric | Target | Engineering work |
|---|---|---|
| Repos per org | 2,000+ | Incremental scan cache, parallel fleet analyze |
| Large monorepo scan | < 5 min | Worker queue, store sharding |
| Fleet snapshot | hourly (Enterprise) | Scheduled Gen3 snapshots + cron |
| Data residency | EU + US + private cell | SaaS control plane regions (started) |

#### Layer 6 — Ecosystem moat

| Item | What we implement |
|---|---|
| Integration marketplace | Backstage, Jira, PagerDuty, Slack, SIEM connectors **certified** |
| Custom rule SDK | Org-specific reasoning rules (Semgrep-style extensibility) |
| Outcome benchmark dataset | Opt-in anonymized “repos like yours improved X%” |
| Marketplace signing | Cryptographic plugin signing (deferred from Gen4 RC1) |

**Final governance gate:** Privacy officer (GDPR at scale), Audit officer (SOC2 Type II report), Security (pen test remediation).

---

## 4. Gen1–Gen3 wiring — current state and planned work

**Rule (unchanged):** Gen1, Gen2, Gen3 engines are **FROZEN**. Only boundary wiring via public APIs — no engine internals.

### What is wired today

| Boundary | Status |
|---|---|
| Scan → Store | ✅ CLI persist (`scan`, `review-pr`) |
| Store → IntelligenceContextProvider | ✅ Copilot, PR gate, API |
| Gen1 → Copilot ContextBuilder | ✅ Read-only |
| Gen2 → ContextBuilder | ⚠️ Only when `fabric` is passed explicitly |
| Gen3 → ContextBuilder | ✅ `load_learning_context` |
| Gen3 ← ConversationSnapshot | ✅ `end_session` → Gen3 timeline feed (RC sprint) |
| PolicyEngine → PR gate | ✅ Team+ profiles |
| AutonomousEngine → Jira | ✅ `jira_ticket` executor |

### What is missing / partial

| Gap | Impact | Planned action (Phase 5 prep) | Engine change? |
|---|---|---|---|
| **ScanService direct persist** | Orchestrator bypasses ScanService; Phase 1.1 incomplete | Route `Orchestrator.run` → ScanService → Store in one write path | No |
| **Dashboard legacy cache** | Split-brain: sync-store vs old cache path | Retire legacy cache; dashboard reads store only | No |
| **Dashboard fleet view** | Fleet CLI works; UI doesn’t show org health | Wire `fabric.summary()`, `stale_repositories()` to dashboard API | No |
| **Gen2 optional in copilot** | Org context often empty unless fabric injected | Orchestrator passes fabric to copilot on Team+ profiles automatically | No |
| **Outcomes webhooks** | Gen5 actions don’t notify external systems | New `integrations/outcomes.py` emitting from AutonomousEngine audit tail | No |
| **Gen3 scheduled snapshots** | CLI only; no cron | Fleet cron / SaaS scheduler for `learning snapshot` | No |
| **Recommendation workflow (2B.7)** | Policy recommendations not actionable end-to-end | Wire recommendation export → Gen5 propose path | No |
| **Store RBAC at read** | API header RBAC only; store reads ungated | TF-3 read boundary on PostgreSQLStore | No |

### Gen1–Gen3 wiring marathon (recommended order — when you return to it)

1. **Phase 1 cleanup** — ScanService persist (closes nervous-system gap)  
2. **Dashboard** — retire cache + fleet view from Gen2 public API  
3. **Orchestrator → Copilot** — auto-inject fabric on Team+ (Gen2 context without caller passing it)  
4. **Outcomes webhooks** — Gen5 audit → external integrations (Slack, PagerDuty stubs)  
5. **Gen3 cron** — scheduled snapshots for Enterprise fleet  
6. **Store read RBAC** — complete TF-3 at store boundary  

All of the above are **composition-only** — documented in [GEN1_3_WIRING_GUIDE.md](docs/architecture/03-integration/GEN1_3_WIRING_GUIDE.md). Any new public API on Platform/Fabric would require a small ADR; no engine logic changes.

---

## 5. Recommended execution order (next 6–12 months)

```
NOW (done)     Gen4 RC certify + freeze
NEXT           Gen1–Gen3 wiring marathon (boundary only — your call when)
PARALLEL       Phase 4 completion: billing, JWKS SSO, SaaS hardening
PHASE 5A       GitHub Check App + PR copilot in Checks UI
PHASE 5B       Runtime bridge (Datadog/Sentry pilot)
PHASE 5C       IDE extensions (MCP-first, then marketplace repos)
PHASE 5D       Specialist depth (SBOM, rule packs, DORA export)
PHASE 6        Scale + marketplace signing + SOC2 observation completion
```

---

## 6. Process commitment — gap audit first, every sprint

Going forward, before any phase is marked complete or frozen:

1. **Reject-first audit** — compare frozen blueprint vs code, public APIs, package layout, tests, integration points  
2. **Omission list** — numbered, architectural only (not quality/style)  
3. **Implement all RC1 omissions**  
4. **Re-audit until zero**  
5. **Independent RC certification**  
6. **Only then** — freeze sign-off and gap matrix update  

This is exactly what caught the 89 Gen4 gaps. Phase 5 will get the same treatment against its blueprint before any “Phase 5 complete” claim.

---

## 7. Diagrams to expect (Phase 5+)

When Phase 5 starts, new folder: `docs/images/version5_phase5_parity/` with:
- Full-stack workflow (updated surfaces: IDE, GitHub App, runtime bridge)
- Phase completion roadmap
- Gap matrix snapshot
- Gen1–3 wiring diagram (boundary-only, no engine boxes merged)

---

If you want, the next document-only deliverable can be a **Phase 5 detailed sprint breakdown** (epics, weeks, dependencies) or a **Gen1–Gen3 wiring sprint plan** with explicit file touch list — still plan-only, no code.
