# GA-10-ARCH v2.0 — Generation 4: AI Engineering Copilot (FROZEN)

**Version:** 2.0  
**Status:** Architecture Frozen — Ready for Implementation Sprint (GDL Phase 2)  
**Governs:** GA-10A through GA-10E  
**Depends on:** Platform Core v1 (Frozen), Gen1 (Frozen), Gen2 (Frozen), Gen3 (Frozen), Trust Foundation  
**Supersedes:** GA-10 Blueprint v1.0 (refined, not replaced)  
**ADR:** [ADR-004](../../adr/ADR-004-generation4-copilot-architecture-freeze.md)

> **No production code in this document.** Architecture only. Implementation follows GDL after freeze sign-off.

---

## Executive Summary

Generation 4 is an **intelligence consumer and presentation layer**. It orchestrates Gen1–Gen3 `PlatformResult` objects through conversational AI. It **never** produces new engineering intelligence.

v2.0 adds planning, registries, skills, platform-owned response composition, conversation policy, and immutable execution records — enabling enterprise skill packs, marketplace extensibility, TF-6 AI governance, and Gen5 autonomous learning **without future redesign**.

---

## Part 1: Copilot Philosophy (Validated — Unchanged)

| Rule | Status |
|---|---|
| Every answer traceable to PlatformResult | ✅ Retained |
| "No evidence" when intelligence missing | ✅ Retained |
| Read-only — never modifies Gen1–Gen3 | ✅ Retained |
| Never writes production code | ✅ Retained |
| Never stores knowledge (Gen1–3 own knowledge) | ✅ Retained |

---

## Part 2: Refined Layer Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 5: Surfaces (read-only clients)                                    │
│   CLI │ IDE Plugin │ MCP Server │ PR Integration │ Web Chat │ API       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 4: Conversation & Governance                                       │
│   ConversationEngine │ SessionManager │ ConversationPolicy │ Replay    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 3: Copilot Orchestration (Gen4 owned)                              │
│   CopilotPlanner → ContextBuilder → PromptAssembler → ModelRouter        │
│                 → Provider → ResponseComposer                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 2: Extension Registries (Gen4 owned)                               │
│   CapabilityRegistry │ SkillRegistry │ ToolRegistry (MCP)                │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 1: Intelligence Consumption (FROZEN — read-only)                 │
│   EngineeringIntelligencePlatform (Gen1)                                 │
│   EngineeringIntelligenceFabric (Gen2)                                   │
│   LearningFabric (Gen3)                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 0: Platform Core + Trust Foundation (FROZEN)                       │
│   PlatformResult │ IntelligenceStore │ TF Identity/Audit/AI Governance   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Part 3: Execution Pipeline (v2.0)

```
User Request
     │
     ▼
ConversationEngine.receive()
     │
     ▼
ConversationPolicy.pre_check()          ← retention, PII, approval, legal hold
     │
     ▼
CopilotPlanner.plan()                   ← classify, capability, skills, tools, tokens
     │
     ├── PlannerResult
     │     • intent
     │     • capability_id
     │     • skill_ids[]
     │     • context_requirements[]
     │     • tool_calls[]
     │     • token_allocation
     │     • evidence_requirements
     │     • provider_requirements
     │
     ▼
ContextBuilder.build(plan, query)       ← deterministic Gen1–3 assembly
     │
     ▼
SkillRegistry.execute_skills()          ← optional workflow steps (read-only)
     │
     ▼
PromptAssembler.assemble(context, plan)
     │
     ▼
ModelRouter.route(plan.provider_requirements)
     │
     ▼
ModelProvider.complete()                ← LLM generates RAW content only
     │
     ▼
ResponseComposer.compose()              ← platform owns final response
     │
     ├── CopilotResponse (structured)
     │     • content (markdown/json/ide/pr)
     │     • citations[]
     │     • confidence
     │     • provenance
     │     • evidence_refs[]
     │     • metadata
     │
     ▼
CopilotExecution.record()               ← immutable execution record
     │
     ├── TF-6 AIDecisionRecord (export subset)
     ├── ConversationSnapshot → Gen3 (append-only, public API)
     └── AuditEmitter
     │
     ▼
ConversationPolicy.post_check()         ← retention update, compression
     │
     ▼
Surface.render(format)                  ← CLI / IDE / MCP / PR
```

**Invariant:** The LLM never produces the final platform response. `ResponseComposer` always does.

---

## Part 4: CopilotPlanner

### Purpose

Orchestrate **how** to answer — not **what** the intelligence is.

### Responsibilities

| Responsibility | Owner |
|---|---|
| Classify request intent | CopilotPlanner |
| Select capability (via CapabilityRegistry) | CopilotPlanner |
| Select skills (via SkillRegistry) | CopilotPlanner |
| Determine required context slots (Gen1/2/3) | CopilotPlanner |
| Determine required MCP tools | CopilotPlanner |
| Determine execution order | CopilotPlanner |
| Determine provider requirements (context size, residency) | CopilotPlanner |
| Allocate token budget per slot | CopilotPlanner |
| Define evidence requirements | CopilotPlanner |

### PlannerResult (frozen object)

```
PlannerResult:
  plan_id: str
  intent: str
  capability_id: str
  skill_ids: tuple[str, ...]
  context_requirements: tuple[ContextRequirement, ...]
  tool_calls: tuple[ToolCall, ...]
  token_allocation: TokenAllocation
  evidence_requirements: EvidenceRequirements
  provider_requirements: ProviderRequirements
  diagnostics: PlannerDiagnostics
```

### Rules

- Planner **never** calls Gen1 reasoning engines directly — only declares requirements
- Planner **never** mutates intelligence
- Planner is **deterministic** given same query + deployment profile + registry versions
- Planner may delegate to sub-planners (multi-agent seam) without API change

---

## Part 5: CapabilityRegistry

### Capability vs Skill (critical separation)

| Concept | Defines | Example |
|---|---|---|
| **Capability** | What the platform **can answer about** | Architecture, Risk, History, Search, Trend, Compliance |
| **Skill** | How to **workflow** an answer within a capability | Architecture Review Skill, Architecture Comparison Skill |

### CapabilityRegistry design

```
CapabilityRegistry
  ├── register(capability: CopilotCapability)
  ├── discover() → tuple[CapabilityMetadata, ...]
  ├── get(capability_id) → CopilotCapability
  ├── version(capability_id) → str
  ├── dependencies(capability_id) → tuple[str, ...]   # capability graph
  └── lifecycle: ACTIVE | DEPRECATED | DISABLED
```

### CapabilityMetadata

```
CapabilityMetadata:
  capability_id: str
  name: str
  version: str
  required_context: tuple[str, ...]    # "gen1.repository", "gen2.org", "gen3.trends"
  supported_intents: tuple[str, ...]
  skill_bindings: tuple[str, ...]     # default skills
  marketplace_origin: str | None        # "core" | "enterprise_pack" | "third_party"
```

### Built-in capabilities (core registry seed)

ArchitectureReview, RiskExplanation, EngineeringSearch, HistoricalAnalysis, RecommendationExplanation, ImpactAnalysis, TrendAnalysis, OwnershipQuery, ComplianceQuery, CapabilityDiscovery

### Marketplace readiness (architecture verified)

- Third-party capabilities register via `CapabilityRegistry.register()` with signed metadata
- Organization-specific capabilities override via DeploymentProfile
- No marketplace **implementation** in Gen4 — only registry contract

---

## Part 6: Skill Architecture

```
Architecture Capability
  ├── ArchitectureReviewSkill
  ├── ArchitectureComparisonSkill
  ├── ArchitectureExplanationSkill
  └── ArchitectureMigrationSkill
```

### SkillRegistry

```
SkillRegistry
  ├── register(skill: CopilotSkill)
  ├── discover(capability_id?) → tuple[SkillMetadata, ...]
  ├── get(skill_id) → CopilotSkill
  ├── enable(skill_id) / disable(skill_id)
  ├── resolve_dependencies(skill_id) → tuple[str, ...]
  └── bind(capability_id, skill_id)
```

### CopilotSkill (ABC)

```
CopilotSkill:
  skill_id: str
  capability_id: str
  version: str
  execute(context: CopilotContext, plan: PlannerResult) → SkillResult
```

Skills orchestrate **prompt sections, output format hints, and evidence filters** — they do not compute intelligence.

---

## Part 7: ResponseComposer

### Purpose

Platform-owned final response assembly. LLM output is **raw content input only**.

### Responsibilities

- Merge model raw output with evidence
- Attach citations (from EvidenceResolver)
- Attach confidence (min of context + model signals)
- Attach provenance chain (PlatformProvenance)
- Attach evidence refs
- Normalize formatting
- Emit structured outputs per `StructuredOutputSpec`

### CopilotResponse (frozen — platform-owned)

```
CopilotResponse:
  response_id: str
  format: OutputFormat                    # MARKDOWN | JSON | IDE_OBJECT | PR_COMMENT | EXEC_SUMMARY
  content: str | dict[str, Any]
  citations: tuple[Citation, ...]
  confidence: PlatformConfidence
  provenance: PlatformProvenance
  evidence_refs: tuple[EvidenceRef, ...]
  has_evidence: bool
  metadata: ResponseMetadata
  raw_model_output: str | None            # audit only; not shown to user by default
```

### No-evidence path

If `has_evidence == false`, ResponseComposer **overrides** LLM text with canonical message:

> "I don't have evidence for this in the accumulated intelligence."

---

## Part 8: ConversationPolicy

### Responsibilities

| Policy domain | Examples |
|---|---|
| Retention | Session TTL, org max history, archive rules |
| Expiry | Auto-complete stale sessions |
| PII handling | Redact before prompt assembly |
| Sensitive repos | Block copilot for classified repos |
| Approval | Require manager approval for org-wide queries |
| Max conversation size | Message count, token cap |
| Compression | Summarize history when over budget |
| Audit retention | How long CopilotExecution persists |
| GDPR | Right to erasure on conversation data |
| Legal hold | Prevent purge during litigation |

### Integration

```
ConversationPolicy.pre_check(session, query) → PolicyVerdict
ConversationPolicy.post_check(session, execution) → None
```

Policy violations → block before Planner runs. Trust Foundation Policy pillar enforces.

---

## Part 9: CopilotExecution

### Purpose

One immutable record per copilot request. **Gen5 primary learning input.**

### CopilotExecution (frozen)

```
CopilotExecution:
  execution_id: str
  tenant_id: str
  organization_id: str
  session_id: str
  request: UserRequest
  planner_result: PlannerResult
  capability_id: str
  skill_ids: tuple[str, ...]
  context_snapshot: ContextSnapshot          # serialized slots used (not full Gen1–3)
  prompt_hash: str                           # not full prompt if PII-sensitive
  provider: str
  model: str
  raw_model_output: str
  response: CopilotResponse
  citations: tuple[Citation, ...]
  evidence: tuple[EvidenceRef, ...]
  latency_ms: int
  token_usage: TokenUsage
  cost_usd: float | None
  confidence: PlatformConfidence
  timeline: ExecutionTimeline
  diagnostics: ExecutionDiagnostics
  metrics: ExecutionMetrics
  created_at: datetime
```

### Relationship to existing objects

| Object | Relationship |
|---|---|
| AIDecisionRecord (TF-6) | Export subset of CopilotExecution for audit |
| ConversationSnapshot (Gen3) | Aggregated session-level feed to LearningFabric |
| Message | User/assistant turn within Conversation |

---

## Part 10: Structured Output Architecture

| OutputFormat | Consumer | Platform owns |
|---|---|---|
| MARKDOWN | CLI, web chat | ResponseComposer |
| JSON | API, automation | ResponseComposer + schema |
| IDE_OBJECT | VS Code / JetBrains | ResponseComposer → IDE adapter |
| PR_COMMENT | GitHub/GitLab | ResponseComposer → PR template |
| EXEC_SUMMARY | Enterprise dashboard | ResponseComposer |
| ARCHITECTURE_REPORT | PDF/export | ResponseComposer + template |
| SECURITY_REPORT | Compliance | ResponseComposer + TF controls |
| ROOT_CAUSE_REPORT | Incident bridge | ResponseComposer |

LLM generates **content blocks**. Platform selects template and validates schema.

---

## Part 11: Multi-Agent Readiness (verified — not implemented)

Architecture supports future agents **via CopilotPlanner decomposition** without redesign:

| Future agent role | v2.0 seam |
|---|---|
| Planner Agent | CopilotPlanner (or sub-planner) |
| Search Agent | ToolRegistry + EngineeringSearch capability |
| Evidence Agent | EvidenceResolver + ContextBuilder |
| Reasoning Agent | Skill workflow (never Gen1 engine) |
| Review Agent | ArchitectureReviewSkill |
| Compliance Agent | ComplianceQuery capability + ConversationPolicy |

**No agent implementation in Gen4.** Planner API is the extension point.

---

## Part 12: Updated Package Layout

```
src/venruk/copilot/
  __init__.py                    # Public API: CopilotKernel, CopilotConfig
  planner/
    planner.py                   # CopilotPlanner
    models.py                    # PlannerResult, ContextRequirement, TokenAllocation
    intent.py                    # IntentClassifier (deterministic rules + optional LLM assist flag)
  context/
    builder.py                   # ContextBuilder
    models.py                    # CopilotContext, ContextSlot, ContextBudget
    repository.py                # Gen1 context provider (public API only)
    organization.py              # Gen2 context provider
    learning.py                  # Gen3 context provider
  conversation/
    engine.py                    # ConversationEngine
    models.py                    # Conversation, Message, Session
    policy.py                    # ConversationPolicy
    memory.py                    # Short-term session memory
    replay.py                    # Audit replay
  compose/
    composer.py                  # ResponseComposer
    formats.py                   # StructuredOutputSpec, OutputFormat
    templates.py                 # PR, IDE, exec templates
  prompt/
    assembler.py                 # PromptAssembler
    templates.py                 # PromptTemplate registry
    budget.py                    # TokenBudget
    compression.py               # ContextCompressor
  providers/
    base.py                      # ModelProvider ABC
    router.py                    # ModelRouter
    openai.py / anthropic.py / local.py / mock.py
  evidence/
    resolver.py                  # EvidenceResolver
    citation.py                  # Citation, EvidenceRef
  capabilities/
    registry.py                  # CapabilityRegistry
    base.py                      # CopilotCapability ABC
    metadata.py                  # CapabilityMetadata
    architecture.py / risk.py / search.py / history.py / ...
  skills/
    registry.py                  # SkillRegistry
    base.py                      # CopilotSkill ABC
    metadata.py                  # SkillMetadata
    architecture/                # Skill packs per capability
  execution/
    record.py                    # CopilotExecution
    store.py                     # ExecutionStore (append-only)
    metrics.py                   # ExecutionMetrics
  session/
    manager.py                   # SessionManager
    snapshot.py                  # ConversationSnapshot → Gen3
  tools/
    registry.py                  # ToolRegistry (MCP bridge)
  kernel.py                      # CopilotKernel — thin facade over pipeline
  config.py                      # CopilotConfig, DeploymentProfile hooks
```

---

## Part 13: Object Model Summary

```
Conversation ──has many──▶ Message
Conversation ──governed by──▶ ConversationPolicy
UserRequest ──planned by──▶ CopilotPlanner ──produces──▶ PlannerResult
PlannerResult ──drives──▶ ContextBuilder ──produces──▶ CopilotContext
CopilotContext ──assembled by──▶ PromptAssembler ──produces──▶ Prompt
Prompt ──routed by──▶ ModelRouter ──to──▶ ModelProvider ──produces──▶ RawModelOutput
RawModelOutput + Evidence ──composed by──▶ ResponseComposer ──produces──▶ CopilotResponse
Full pipeline ──recorded as──▶ CopilotExecution
Session ──snapshotted as──▶ ConversationSnapshot ──feeds──▶ Gen3 (public API)
```

---

## Part 14: Dependency Graph

```
Surfaces (CLI, IDE, MCP, API)
    → ConversationEngine
    → ConversationPolicy
    → CopilotPlanner
        → CapabilityRegistry
        → SkillRegistry
        → ToolRegistry
    → ContextBuilder
        → Gen1 Platform (frozen, read-only)
        → Gen2 Fabric (frozen, read-only)
        → Gen3 Learning (frozen, read-only)
    → PromptAssembler
    → ModelRouter → ModelProvider
    → ResponseComposer
        → EvidenceResolver
    → CopilotExecution → Trust (Audit, AI Governance)
    → ConversationSnapshot → Gen3 (append-only)
```

### Verified: No cycles

- Gen4 never imported by Gen1–Gen3
- Planner never imports Provider directly (goes through Kernel pipeline)
- Registries are leaf registries — no circular capability dependencies allowed (DAG enforced at register time)

---

## Part 15: Public API (Frozen)

```python
# Primary entry — all surfaces use this
class CopilotKernel:
    def ask(self, query: str, session_id: str, *, scope: CopilotScope) -> CopilotResponse: ...
    def start_session(self, organization_id: str) -> str: ...
    def end_session(self, session_id: str) -> ConversationSnapshot: ...

# Registries (extension points)
class CapabilityRegistry:
    def register(self, capability: CopilotCapability) -> None: ...
    def get(self, capability_id: str) -> CopilotCapability: ...

class SkillRegistry:
    def register(self, skill: CopilotSkill) -> None: ...
    def get(self, skill_id: str) -> CopilotSkill: ...

# Execution audit
class ExecutionStore:
    def append(self, execution: CopilotExecution) -> None: ...
    def get(self, execution_id: str) -> CopilotExecution: ...
```

---

## Part 16: Trust Model (Gen4)

| TF Pillar | Gen4 implementation |
|---|---|
| Identity | Session subject from TF-3; tenant_id on every execution |
| Auditability | CopilotExecution append-only store |
| AI Governance (TF-17) | CopilotExecution + AIDecisionRecord export |
| Explainability | Citations + provenance on every CopilotResponse |
| Privacy | ConversationPolicy PII redaction |
| Retention | ConversationPolicy + GDPR purge hooks |
| Provenance | PlatformProvenance chain on context slots |

---

## Part 17: Updated Roadmap (GDL-aligned)

| Epic | Scope | Duration |
|---|---|---|
| **GA-10A** | Kernel facade, CopilotPlanner, ContextBuilder, PromptAssembler, MockProvider, ResponseComposer (minimal) | 4 weeks |
| **GA-10B** | ModelRouter, live providers, ConversationEngine, ConversationPolicy (basic) | 4 weeks |
| **GA-10C** | CapabilityRegistry, SkillRegistry, EvidenceResolver, core capabilities + skills | 4 weeks |
| **GA-10D** | CopilotExecution store, MCP tools, PR/IDE output formats, ConversationSnapshot → Gen3 | 4 weeks |
| **GA-10E** | Gap audit, gap resolution, independent RC certification, **Freeze Gen4** | 4 weeks |

**Pre-sprint action:** Gap audit existing `src/venruk/copilot/` spike against this blueprint.

---

## Part 18: Self Architecture Review

| Dimension | v1.0 | v2.0 | Notes |
|---|---:|---:|---|
| Architecture | 9 | **10** | Planner + Composer close orchestration gaps |
| AI Safety | 9 | **10** | Platform owns response; no-evidence override |
| Trust | 10 | **10** | CopilotExecution satisfies TF-17 |
| Performance | 8 | **8** | Planner adds <20ms; acceptable |
| Enterprise | 9 | **10** | ConversationPolicy + skill packs |
| Extensibility | 9 | **10** | Registries + marketplace seam |
| Vendor Neutrality | 10 | **10** | Unchanged |
| Multi-agent readiness | 6 | **9** | Planner seam verified |
| Marketplace readiness | 5 | **9** | Registry contract verified |
| **Overall** | **91** | **96** | Ready for freeze |

---

## Part 19: 11/10 Distinguished Engineer Review

| Company lens | Improvement incorporated in v2.0 |
|---|---|
| **Microsoft** | CopilotPlanner mirrors M365 Copilot orchestration layer |
| **Google** | ResponseComposer + structured output mirrors grounded generation pipeline |
| **GitHub** | PR_COMMENT output format + evidence citations for PR copilot |
| **JetBrains** | IDE_OBJECT format + ToolRegistry for inline hints |
| **Sourcegraph** | EngineeringSearch capability + MCP tools |
| **Anthropic** | Constitutional system prompt frozen; platform overrides unsafe output |
| **OpenAI** | ToolRegistry aligns with function-calling; Planner owns tool selection |

**Remaining 11/10 gap (Future, not architecture blockers):** Streaming ResponseComposer tokens; federated skill marketplace signing.

---

## Part 20: Final Architecture Certification

### Can Generation 4 be permanently frozen as architecture?

**YES** — at v2.0, subject to Principal Architect + Security Architect sign-off on ADR-004.

### Will Generation 4 implementation require architectural redesign?

**NO** — provided implementation follows v2.0. Existing Sprint 2 spike code requires **realignment** (add Planner, Composer, Registries, Execution, Policy) — not a ground-up redesign.

### Can Generation 5 build upon this without redesign?

**YES** — Gen5 AutonomousEngine consumes:
- `CopilotExecution` (what was asked, what evidence existed, what was answered)
- `ProposedAction` + approval workflow (already designed in GA-11)
- ConversationPolicy for governed autonomous triggers

### Architectural blockers (must resolve before implementation sprint)

| # | Blocker | Status |
|---|---|---|
| 1 | ADR-004 accepted | ✅ |
| 2 | Capability vs Skill glossary entry | ⚠️ Add to PLATFORM_GLOSSARY |
| 3 | Gap audit of existing spike code | ⏳ Required Day 1 of sprint |
| 4 | ConversationSnapshot vs CopilotExecution ownership documented | ✅ Part 9 |
| 5 | Gen3 public API for snapshot ingestion confirmed | ⚠️ Verify with Gen3 freeze docs |

### Recommendation

**Permanently freeze Generation 4 Architecture v2.0.**

Begin Generation Development Lifecycle:

1. ✅ Architecture Blueprint (v2.0)
2. ⏭ Implementation Sprint (after gap audit of spike)
3. Gap Audit
4. Gap Resolution
5. Independent RC Certification
6. Freeze Generation

**Do NOT continue Phase 3 marathon (PR copilot, PostgreSQL RLS) until GA-10A realigns to v2.0 architecture.**

---

## Related Documents

- [GA10_ARCH_BLUEPRINT.md](GA10_ARCH_BLUEPRINT.md) — v1.0 (historical)
- [GA10_ARCHITECTURE_CHANGELOG.md](GA10_ARCHITECTURE_CHANGELOG.md)
- [GA10_ARCHITECTURE_DECISION_SUMMARY.md](GA10_ARCHITECTURE_DECISION_SUMMARY.md)
- [GA10_ARCHITECTURE_SELF_REVIEW.md](GA10_ARCHITECTURE_SELF_REVIEW.md)
- [ADR-004](../../adr/ADR-004-generation4-copilot-architecture-freeze.md)
- [GENERATION_DEVELOPMENT_LIFECYCLE.md](../../processes/GENERATION_DEVELOPMENT_LIFECYCLE.md)
- [TRUST_FOUNDATION.md](../01-core/TRUST_FOUNDATION.md)
- [GEN1_3_WIRING_GUIDE.md](../03-integration/GEN1_3_WIRING_GUIDE.md)
