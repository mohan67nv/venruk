# VENRUK 2031 — SESSION 3 OF 3
## Adaptive Engineering Intelligence Workspace · Experience Layer · 10 Capabilities
## Cursor Composer 2.5 · Run AFTER Face Sprint (stable) + Foundation Sprint (backend stable)
## 65 widgets do not change · Rendering engine does not change · BFF endpoints are extended, not replaced

**Status:** ✅ **Architecture RC complete** (Y31–Y38 green) — **production GA via Phase 6 P6-E9**  
**Last updated:** 2026-07-01  
**Phase 6 track:** [PHASE6_SPRINT_PLAN.md](../03-integration/PHASE6_SPRINT_PLAN.md) epic P6-E9 (sprints P6-10–P6-14, P6-17)  
**Blueprint:** [phase6/PHASE6_ARCH_BLUEPRINT.md](../03-integration/phase6/PHASE6_ARCH_BLUEPRINT.md) §6  
**Entry gate:** GATE-D2 GO — [PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md](../../platform_qualification/PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md)

---

## Implementation status (2026-07-01)

| Part | Module(s) | RC tests | Phase 6 production work |
|---|---|---|---|
| Part 1 TierFeatureGate | `platform/tier_gate.py` | ✅ Y31 | Compose latency metrics (P6-10) |
| Part 2 Experience Layer | `platform/composition.py`, `platform/intent.py`, `platform/personalization.py` | ✅ Y33 | Intent accuracy monitoring (P6-10) |
| Part 3 Finding Fingerprint | `intelligence/fingerprint.py`, `intelligence/memory_store.py` | ✅ Y32 | pgvector on production Postgres (P6-12) |
| Part 4 Augmentation | `intelligence/augmentation.py` | ✅ Y35 | ModelRouter cost caps (P6-15) |
| Part 5 Platform Intelligence | `intelligence/*` domains | ✅ Y34 | Threat 60s SLO soak (P6-11) |
| Part 6 Reasoning Layer | `reasoning/*` | ✅ Y35 | Explainability governance review (P6-14) |
| Part 7 Ten capabilities | `pipeline/continuous.py`, `cli/commands/watch.py`, etc. | ✅ Y36 | `venruk watch` soak (P6-11) |
| Part 8–10 Modes + BFF + VDS | `dashboard/v1_routes.py`, `dashboard/web/src/vds/` | ✅ Y37 | Persona matrix on staging (P6-13) |
| Architecture tests | `tests/architecture/test_2031_*.py` | ✅ Y37–Y38 | Re-audit at P6-17 |

**Verification command:**

```bash
pytest tests/architecture/test_2031_architecture_green.py \
  tests/architecture/test_2031_persona_matrix_green.py \
  tests/architecture/test_y38_ga_gate_green.py -v
```

---

## WHAT THIS SPRINT IS — READ CAREFULLY

The Face Sprint built:
- 65 React widget components (Widget Registry)
- 9 static mode configurations (StaticModeComposition)
- Basic Platform Intelligence (Engineering, Security, Architecture, Delivery)
- Basic Reasoning Layer (Insight Engine, Recommendation Engine)
- WorkspaceCompositionStrategy protocol in `src/venruk/platform/composition.py`

The Foundation Sprint built:
- SLOs, observability, OpenTelemetry
- Storage tiers, incremental analysis, data residency, encryption
- Enterprise hardening, real-time SSE, fleet materialization

**This sprint adds three things — nothing else:**

1. **Experience Layer** — AdaptiveCompositionEngine replaces StaticModeComposition for Business/Enterprise tiers
2. **Full Platform Intelligence** — Memory, Organization, Conversation, Prediction, Business, Threat domains
3. **Ten 2031 capabilities** plugging into Platform Intelligence

**The 65 widgets are unchanged. The rendering engine is unchanged. The architecture law is unchanged.**

What changes is what happens between EngineeringProjection and the Widget Registry: the intelligence that selects which widgets appear, in what order, for this specific user, right now.

---

## READ BEFORE WRITING ANY CODE

```
1.  VENRUK_FACE_ARCHITECTURE2.md          ← definitive layer architecture
2.  WIDGETS.md                            ← 65 widgets and their DTOs (unchanged)
3.  src/venruk/platform/composition.py   ← WorkspaceCompositionStrategy (from Face Sprint)
4.  src/venruk/dashboard/web/src/         ← confirm all 65 widgets exist and render
5.  src/venruk/projections/               ← Projection Builder, existing projections
6.  src/venruk/intelligence/              ← existing intelligence services
7.  src/venruk/platform/tier_gate.py     ← TierFeatureGate (Y31 — implemented)
8.  .venruk/store/snapshots/latest.json  ← real live data
9.  FACE_FREEZE_v3_ARB_REPORT.md         ← architecture law
10. phase6/PHASE6_ARCH_BLUEPRINT.md      ← Phase 6 production scope (P6-E9)
```

**Preconditions (satisfied as of MRP-16):**

- ✅ Face Sprint RC — 65 widgets frozen
- ✅ Foundation Sprint — SLOs, storage tiers, observability
- ✅ GATE-D2 GO — Phase 6 implementation authorized
- ✅ Architecture RC — Y31–Y38 green

**For P6-E9 production work only** (not new architecture):

- Confirm pgvector extension available in target Postgres
- Confirm threat feed credentials in staging/production
- Confirm ModelRouter tenant cost caps configured

**Stop and tell Manu if architecture RC tests fail.**

---

## THE FULL ARCHITECTURE STACK

```
Compute Plane                     → already built, unchanged
IntelligenceSnapshot              → already built, unchanged
Engineering Workspace             → already built, presentation-free, unchanged
Projection Builder                → already built, unchanged
Engineering Projection            ← THE HANDOFF — nothing below reads scanners directly

Platform Intelligence (basic)     → Face Sprint built: Engineering, Security, Architecture, Delivery
Platform Intelligence (full)      ← THIS SPRINT: + Memory, Organization, Conversation,
                                    Prediction, Business, Threat Intelligence

Reasoning Layer (basic)           → Face Sprint built: Insight Engine, Recommendation Engine
Reasoning Layer (full)            ← THIS SPRINT: + Prediction Engine, Decision Intelligence,
                                    Explainability Engine

Experience Layer                  ← THIS SPRINT builds entirely:
  Experience Engine               ← reads context → classifies user intent
  Personalization Engine          ← user profile, preferences, learned behavior
  Adaptive Composition Engine     ← dynamically selects + orders widgets

TierFeatureGate                   ← THIS SPRINT: routes to static (Face) or adaptive (2031) path

Widget Registry (65 widgets)      → Face Sprint — DO NOT MODIFY
Rendering Engine (Next.js)        → Face Sprint — DO NOT MODIFY
```

---

## PART 1 — TIER FEATURE GATE

Create `src/venruk/platform/tier_gate.py`. This controls which capabilities each tenant accesses and which composition path is used.

```python
from enum import Enum

class Tier(Enum):
    COMMUNITY  = "community"
    FREE       = "free"
    PRO        = "pro"
    TEAM       = "team"
    BUSINESS   = "business"
    ENTERPRISE = "enterprise"

PLATFORM_INTEL_DOMAINS: dict[Tier, list[str]] = {
    Tier.COMMUNITY:  ["engineering", "security", "architecture", "delivery"],
    Tier.FREE:       ["engineering", "security", "architecture", "delivery"],
    Tier.PRO:        ["engineering", "security", "architecture", "delivery"],
    Tier.TEAM:       ["engineering", "security", "architecture", "delivery",
                      "organization", "memory"],
    Tier.BUSINESS:   ["engineering", "security", "architecture", "delivery",
                      "organization", "memory", "conversation", "prediction",
                      "business", "threat"],
    Tier.ENTERPRISE: ["engineering", "security", "architecture", "delivery",
                      "organization", "memory", "conversation", "prediction",
                      "business", "threat", "repository", "quality", "ownership"],
}

COMPOSITION_STRATEGY: dict[Tier, str] = {
    Tier.COMMUNITY:  "static",
    Tier.FREE:       "static",
    Tier.PRO:        "static",
    Tier.TEAM:       "static",
    Tier.BUSINESS:   "adaptive",   # 2031 experience
    Tier.ENTERPRISE: "adaptive",
}

BYOK_AI_ENABLED: set[Tier] = {
    Tier.COMMUNITY, Tier.FREE, Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE
}  # BYOK available on all tiers

MANAGED_AI_OPS_MONTHLY: dict[Tier, int] = {
    Tier.COMMUNITY:  0,
    Tier.FREE:       0,         # BYOK only
    Tier.PRO:        200,
    Tier.TEAM:       2_000,
    Tier.BUSINESS:   20_000,
    Tier.ENTERPRISE: -1,        # unlimited
}

class TierFeatureGate:
    def get_composition_strategy(self, tenant: TenantConfig) -> WorkspaceCompositionStrategy:
        strategy = COMPOSITION_STRATEGY.get(tenant.tier, "static")
        if strategy == "adaptive":
            return AdaptiveCompositionEngine()
        return StaticModeComposition()

    def get_available_domains(self, tenant: TenantConfig) -> list[str]:
        return PLATFORM_INTEL_DOMAINS.get(tenant.tier, PLATFORM_INTEL_DOMAINS[Tier.FREE])

    def can_use_managed_ai(self, tenant: TenantConfig) -> bool:
        return MANAGED_AI_OPS_MONTHLY.get(tenant.tier, 0) > 0 or tenant.byok_key_configured

    def can_use_byok(self, tenant: TenantConfig) -> bool:
        return tenant.tier in BYOK_AI_ENABLED
```

Apply `TierFeatureGate` in the BFF on every workspace request. The composition strategy is injected by the gate — never hardcoded in the endpoint.

---

## PART 2 — EXPERIENCE LAYER

### 2.1 Experience Engine

```python
# src/venruk/experience/engine.py

@dataclass
class WorkspaceContext:
    mode_id: str
    user_id: str
    tenant_id: str
    repo_id: str
    profile: ReportProfile
    density: Density
    session_history: list[str]       # recent mode navigation
    workspace_state: dict            # current projection state
    time_of_day: str
    release_imminent: bool
    active_incidents: list[str]
    user_goals: list[str]

class UserIntent(str, Enum):
    MORNING_STANDUP    = "morning_standup"      # developer checking in at day start
    SPRINT_PLANNING    = "sprint_planning"      # planning the week's work
    SECURITY_REVIEW    = "security_review"      # investigating a security concern
    RELEASE_PREP       = "release_prep"         # preparing for a deployment
    INCIDENT_RESPONSE  = "incident_response"    # active incident — find the problem
    EXECUTIVE_BRIEFING = "executive_briefing"   # CTO getting a status update
    ARCHITECTURE_REVIEW = "architecture_review" # reviewing structural health
    ROUTINE_MONITORING = "routine_monitoring"   # regular check, no specific concern
    INVESTIGATION      = "investigation"        # following a thread of concern

@dataclass(frozen=True)
class WorkspaceIntent:
    primary_intent: UserIntent
    confidence: float
    evidence: list[str]             # which signals drove this classification
    suggested_widgets: list[str]    # initial widget recommendation

class ExperienceEngine:
    async def classify_intent(self, context: WorkspaceContext) -> WorkspaceIntent: ...
    async def detect_urgency_signals(self, projection: EngineeringProjection) -> list[str]: ...
```

### 2.2 Personalization Engine

```python
# src/venruk/experience/personalization.py

@dataclass
class UserProfile:
    user_id: str
    preferred_density: Density
    widget_preferences: dict[str, list[str]]  # mode → [pinned widget IDs]
    dismissed_widgets: set[str]
    mode_navigation_frequency: dict[str, int]
    expertise_signals: dict[str, float]       # engineering/security/exec 0-1

class PersonalizationEngine:
    async def get_profile(self, user_id: str) -> UserProfile: ...
    async def update_from_session(self, user_id: str, session: dict) -> None: ...
    async def apply_preferences(self, widgets: list[WidgetDTO],
                                 profile: UserProfile) -> list[WidgetDTO]: ...
```

### 2.3 Adaptive Composition Engine

```python
# src/venruk/experience/adaptive_composition.py

class AdaptiveCompositionEngine:
    """
    Business and Enterprise tier implementation of WorkspaceCompositionStrategy.

    Pipeline:
    1. ExperienceEngine classifies user intent from context signals
    2. Available domains filtered by TierFeatureGate
    3. All 65 widgets scored for relevance to classified intent
    4. PersonalizationEngine applies user preferences
    5. Density limit applied (summary=4, standard=8, forensic=16)
    6. Profile-aware field redaction applied
    7. Returns ordered list of WidgetDTO

    The 65 widget COMPONENTS are unchanged from the Face Sprint.
    Only the selection and ordering changes.
    AdaptiveCompositionEngine never removes user-pinned widgets.
    """
    DENSITY_LIMITS = {"summary": 4, "standard": 8, "forensic": 16}

    async def compose(
        self,
        projection: EngineeringProjection,
        context: WorkspaceContext,
        profile: ReportProfile,
        density: Density,
    ) -> list[WidgetDTO]: ...
```

---

## PART 3 — FINDING FINGERPRINTING (LOAD-BEARING FOR MEMORY)

**This is the single most important implementation detail in this sprint.** Without stable fingerprints, Engineering Memory breaks silently, Decision Queue loses historical context, and the temporal model collapses.

When a developer adds a line above a vulnerable function, the line number changes. When a file is renamed, the path changes. The fingerprint must survive these changes.

```python
# src/venruk/intelligence/fingerprint.py

@dataclass(frozen=True)
class FindingFingerprint:
    """
    Composite fingerprint that survives refactoring, renames, and line shifts.

    Identity strategy (primary → fallback → collision):
    1. PRIMARY: normalized AST fragment hash
       - content normalized for whitespace and variable names
       - survives formatting changes and minor refactors
    2. STRUCTURAL: {language, file_path, enclosing_class, enclosing_function, rule_id}
       - survives whitespace and formatting changes
    3. CONTEXTUAL: hash of ±5 lines of surrounding context
       - used when AST unavailable (binary files, languages without AST support)

    Matching strategy:
    - Match on PRIMARY alone when available (strongest signal)
    - Fall back to STRUCTURAL + CONTEXTUAL when AST unavailable
    - Cross-file move detection: same PRIMARY, different file_path → FindingTransition("moved")
    - Collision: two findings share a fingerprint → most recent wins + audit entry

    Cross-scanner deduplication:
    - If Semgrep AND native Venruk both report the same vulnerability:
      same {rule_family, PRIMARY fingerprint} → deduplicate
      → one Finding entity with source_scanners: ["venruk-native", "semgrep"]
    """
    primary: str          # normalized AST fragment hash (strongest signal)
    structural: str       # {language, file_path, enclosing_class, enclosing_function, rule_id}
    contextual: str       # hash of ±5 lines surrounding context
    rule_family: str      # for cross-scanner deduplication

class FindingFingerprintEngine:
    async def compute(self, finding: RawFinding, ast: ASTFragment | None) -> FindingFingerprint:
        primary = self._hash_ast_fragment(ast) if ast else None
        structural = self._hash_structural({
            "language": finding.language,
            "file_path": finding.file_path,
            "enclosing_class": finding.enclosing_class,
            "enclosing_function": finding.enclosing_function,
            "rule_id": finding.rule_id,
        })
        contextual = self._hash_context(finding.context_lines)
        return FindingFingerprint(
            primary=primary or structural,
            structural=structural,
            contextual=contextual,
            rule_family=finding.rule_family,
        )

    async def match(
        self, fingerprint: FindingFingerprint, existing: list[Finding]
    ) -> Finding | None:
        """Find the existing finding that matches this fingerprint."""
        # Try PRIMARY match first (strongest)
        # Fall back to STRUCTURAL + CONTEXTUAL
        # Return None if no match (new finding)
        # Emit FindingTransition("moved") if PRIMARY matches but file_path changed

    async def deduplicate(
        self, findings: list[RawFinding]
    ) -> list[Finding]:
        """
        Cross-scanner deduplication.
        Same {rule_family, PRIMARY fingerprint} → one Finding entity,
        with source_scanners: ["venruk-native", "semgrep", ...]
        """
```

---

## PART 4 — INTELLIGENCE AUGMENTATION LAYER

**This layer is what differentiates Venruk from a sorted list.** It sits inside the Domain Intelligence Plane, between EngineeringWorkspace and the Projection Layer.

```python
# src/venruk/intelligence/augmentation.py

@dataclass(frozen=True)
class AugmentedBrief:
    """
    AI-generated engineering brief with full evidence chain.
    Every sentence cites at least one evidence_ref from the snapshot.
    """
    narrative: str
    evidence_refs: list[str]      # snapshot field paths that support each claim
    confidence: Literal["high", "medium", "low"]
    model_identity: str           # which model generated this brief
    deterministic_fallback: str   # always available, AI-optional

@dataclass(frozen=True)
class AugmentedDecisionQueue:
    """AI-reranked Decision Queue with reasoning."""
    decisions: list[AugmentedDecision]
    rerank_rationale: str
    model_identity: str

@dataclass(frozen=True)
class AutoFixCandidate:
    """AI-generated fix suggestion, beyond ruff --fix."""
    finding_id: str
    fix_code: str
    explanation: str
    evidence_refs: list[str]
    confidence: Literal["high", "medium", "low"]
    requires_human_review: bool   # always True for semantic fixes

class IntelligenceAugmentation:
    """
    Sits INSIDE the domain plane, between EngineeringWorkspace and ProjectionBuilder.
    Inputs:  EngineeringWorkspace + evidence IDs from snapshot
    Outputs: AugmentedBrief, AugmentedDecisionQueue, AutoFixCandidates

    Contract (non-negotiable):
    - Every AI-generated sentence cites ≥1 evidence_ref from snapshot
    - Evidence refs are validated against current snapshot before including
    - Confidence score attached to every AI claim (high/medium/low)
    - Human override: engineer rejects AI ranking with reason → logged in Decision audit trail
    - Override stored immutably: actor, reason, original_rank, override_rank, timestamp
    - AI augmentation is OPTIONAL: system fully functional with deterministic brief
    - Model identity logged with snapshot: {model_provider, model_id, model_version}
    - NEVER invents findings, scores, or metrics not in the snapshot
    - If answer not in snapshot: falls back to deterministic result
    """

    brief_provider: BriefProvider      # DeterministicBriefProvider by default
    model_router: ModelRouter | None   # None = no AI configured

    async def augment(self, workspace: EngineeringWorkspace) -> AugmentedIntelligence: ...
```

---

## PART 5 — FULL PLATFORM INTELLIGENCE DOMAINS

Extend `src/venruk/intelligence/` with the domains not yet implemented. Each domain feeds the EngineeringProjection, which feeds the Widget Registry.

### 5.1 Memory Intelligence (Team+ tier)

```python
# src/venruk/intelligence/memory/store.py
# Requires: pgvector PostgreSQL extension

@dataclass(frozen=True)
class MemoryRecord:
    """A single engineering decision in vector space for semantic recall."""
    memory_id: str
    finding_fingerprint: str      # the FindingFingerprint.primary from Part 3
    finding_category: str
    decision: Literal["fixed", "suppressed", "accepted_risk", "marked_fp",
                       "deferred", "auto_remediated"]
    decision_reason: str
    actor: str                    # hashed for fleet-wide privacy
    time_to_decision_hours: float
    recommendation_rank: int      # position in Decision Queue when acted on
    embedding: list[float]        # pgvector — semantic embedding of finding + context
    tenant_id: str                # hashed for anonymisation in fleet learning
    created_at: str

class EngineeringMemoryStore:
    """pgvector semantic recall. Semantics, not exact match."""
    async def add_memory(self, finding: FindingRecord, decision: str,
                          reason: str, actor: str) -> MemoryRecord:
        embedding = await self.embedder.embed(
            f"{finding.category} {finding.description} {finding.file_path}"
        )
        # INSERT with pgvector embedding

    async def recall(self, finding: FindingRecord, limit: int = 5) -> list[MemoryRecord]:
        """SELECT ... ORDER BY embedding <=> $query_embedding LIMIT $limit"""

    async def pattern_summary(self, category: str) -> PatternSummary:
        """Fleet-wide: what happens to findings in this category?"""
```

Decision Queue item memory enrichment (add to existing Decision Queue widget data):

```python
# DecisionQueueItem enriched with memory context:
{
    "action": "Fix SQL injection in payment/checkout.py",
    "effort": "S",
    "confidence": "high",
    "memory_context": {
        "times_seen": 47,
        "fixed": 43,
        "accepted_risk": 4,
        "avg_fix_hours": 3.2,
        "fleet_fix_rate": 0.91,
        "note": "4 accepted as risk: all in modules flagged for deprecation — deprecation cancelled"
    }
}
```

### 5.2 Organization Intelligence (Team+ tier)

```python
# src/venruk/intelligence/organization/

@dataclass(frozen=True)
class TeamHealthRecord:
    """Team-level metrics ONLY. Never individual engineer metrics."""
    team_id: str
    team_name: str
    repos: list[str]
    health_score: float
    health_trend: Literal["improving", "stable", "degrading"]
    risk_trend: Literal["reducing", "stable", "growing"]
    mean_time_to_fix_hours: float
    regression_rate: float
    recommendation_acceptance_rate: float

@dataclass(frozen=True)
class CrossRepoPropagation:
    """A vulnerability pattern spreading across repos."""
    pattern_id: str
    category: str
    description: str
    affected_repos: list[str]
    propagation_vector: Literal["shared_library", "copy_paste", "team_practice", "unknown"]
    spread_velocity: float  # repos per day

@dataclass(frozen=True)
class IndustryBenchmark:
    """Anonymised comparison to fleet peers. No names. No company data."""
    category: str
    your_value: float
    industry_p25: float
    industry_p50: float
    industry_p75: float
    percentile: float
    trend_vs_industry: Literal["outperforming", "in_line", "underperforming"]
```

### 5.3 Conversation Intelligence (Business+ tier)

```python
# src/venruk/intelligence/conversation/

@dataclass(frozen=True)
class ConversationTurn:
    role: Literal["user", "assistant"]
    content: str
    evidence_refs: list[str]    # exact snapshot field paths cited
    confidence: Literal["high", "medium", "low"]
    grounded: bool              # False → stated as "not in current scan"
    timestamp: str

class EngineeringAssistant:
    """
    Grounding contract (non-negotiable):
    - Every factual claim cites ≥1 evidence_ref from the snapshot
    - Evidence refs validated against snapshot before including
    - If answer not in snapshot: "I don't have that in the current scan."
    - NEVER invents findings, scores, or metrics
    - NEVER answers from model training data — only from snapshot
    """
    async def ask(self, question: str,
                   projection: EngineeringProjection) -> ConversationTurn: ...
    async def suggest_followups(self, answer: ConversationTurn) -> list[str]: ...
```

MCP tool — enables Cursor, Claude Code, and other agents to query Venruk:
```python
@mcp_tool("venruk_ask")
async def venruk_ask(question: str, repo_id: str) -> str:
    """Ask Venruk a grounded question about the engineering state of a repository."""
```

### 5.4 Prediction Intelligence (Business+ tier)

```python
# src/venruk/intelligence/prediction/

@dataclass(frozen=True)
class TrendForecast:
    metric: str
    current_value: float
    projected_30d: float
    projected_90d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None
    target_value: float | None
    confidence: Literal["high", "medium", "low"]
    methodology: str  # "linear-regression-v1"
```

### 5.5 Business Intelligence (Business+ tier)

```python
# src/venruk/intelligence/business/

@dataclass(frozen=True)
class BusinessImpact:
    """
    Estimated business exposure. Never a dollar amount — too uncertain.
    
    Model:
    exposure = exploit_probability × blast_radius_multiplier × base_exposure_estimate
    
    exploit_probability: confirmed reachable critical = 0.35, unreachable = 0.02
    blast_radius: auth/payment/session = 3.0×, internal = 0.3×
    """
    finding_id: str
    exploit_probability: float
    blast_radius_multiplier: float
    exposure_level: Literal["critical", "high", "medium", "low"]  # never a dollar
    fix_roi_score: float            # relative — higher = fix this first
    context: str                    # "Payment module, customer data at risk"
    methodology: str                # transparent: "heuristic-v1"
```

### 5.6 Threat Intelligence (Team+ tier, 60-second SLO)

```python
# src/venruk/intelligence/threat_intelligence.py

@dataclass(frozen=True)
class CVEAlert:
    cve_id: str
    published_at: str
    alert_delivered_at: str
    latency_seconds: float          # SLO: < 60. Measured and logged.
    cvss_score: float
    affected_packages: list[str]
    affected_findings: list[str]    # finding IDs in this repo
    reachable_findings: list[str]   # confirmed reachable subset
    mitigation: str | None

class ThreatIntelligenceMonitor:
    """
    Subscribes to NVD, GitHub Advisory, OSV feeds.
    SLO: CVE published → workspace alert in < 60 seconds. Zero tolerance.
    Cross-references against dependency graph in current snapshot.
    Broadcasts CVEAlert via SSE on match.
    """
    async def start_monitoring(self) -> None: ...
    async def ingest_cve(self, cve: CVEData, feed: str) -> CVEAlert | None: ...
```

---

## PART 6 — FULL REASONING LAYER ADDITIONS

### 6.1 Prediction Engine

```python
# src/venruk/reasoning/prediction_engine.py

class PredictionEngine:
    """Synthesises predictions from PredictionIntelligence with confidence scores."""
    async def forecast(self, projection: EngineeringProjection) -> list[TrendForecast]: ...
```

### 6.2 Decision Intelligence Engine

```python
# src/venruk/reasoning/decision_intelligence.py

class DecisionIntelligenceEngine:
    """
    ROI-weighted Decision Queue.
    Compares options, calculates cost-vs-benefit, evaluates tradeoffs.
    Result feeds DecisionQueueWidget's ranking.
    """
    async def rank_with_roi(
        self, recommendations: list[Recommendation]
    ) -> list[ScoredDecision]: ...
```

### 6.3 Explainability Engine

```python
# src/venruk/reasoning/explainability.py

class ExplainabilityEngine:
    """
    Every AI conclusion exposes: why, evidence, confidence, sources, alternatives.
    Non-negotiable for all AI-generated content.
    """
    async def explain(self, conclusion: AIConclusion) -> Explanation: ...
    async def build_evidence_trail(self, recommendation: Recommendation) -> EvidenceTrail: ...
```

---

## PART 7 — THE TEN 2031 CAPABILITIES

All plug into Platform Intelligence. All ship this sprint.

### Capability 1 — Ambient Continuous Intelligence

```python
# src/venruk/pipeline/continuous.py

class ContinuousIntelligenceEngine:
    """
    File-watching incremental scanner.
    In venruk watch mode: no scan button. Workspace updates automatically.
    Uses snapshot.parent_snapshot_id + changed_paths from Foundation Sprint.
    SLO: workspace update within 5 seconds of file save.
    """
    async def start(self) -> None: ...
    async def _on_file_changed(self, changed_paths: list[Path]) -> None:
        # Incremental scan → delta → merge into snapshot → SSE patch broadcast
```

CLI: `venruk watch`, `venruk watch --port 8000`, `venruk watch --since HEAD`

### Capability 2 — AI Code Provenance

```python
# src/venruk/intelligence/provenance.py

class TrustLevel(Enum):
    HUMAN_AUTHORED_REVIEWED   = "human_authored_reviewed"    # risk multiplier 1.0×
    HUMAN_AUTHORED_UNREVIEWED = "human_authored_unreviewed"  # 1.1×
    AI_GENERATED_REVIEWED     = "ai_generated_reviewed"      # 1.2×
    AI_GENERATED_UNREVIEWED   = "ai_generated_unreviewed"    # 1.5×
    UNKNOWN                   = "unknown"                    # 1.3×

class ProvenanceAnalyser:
    """Pure git analysis — no external API calls. Reads git history + commit messages."""
    async def analyse(self, repo_path: Path) -> ProvenanceMap: ...
```

Trust badges on every finding in every mode:
- [H] Human authored and reviewed
- [A] AI generated, human reviewed
- [A!] AI generated, NOT reviewed — risk multiplied 1.5×
- [?] Unknown authorship

### Capability 3 — Autonomous Remediation

```python
# src/venruk/fixes/autonomous.py

class AutonomousRemediationEngine:
    """
    Generates fix → validates against test suite → opens PR → awaits human approval.
    
    Eligibility: effort_band in [XS, S, M] AND confidence in [high, medium].
    Max 3 attempts per finding.
    Tests MUST pass before PR opens.
    Human approval ALWAYS required before merge — no exceptions, ever.
    Full RemediationRecord written for every state transition.
    """
    async def remediate(self, finding: FindingRecord) -> RemediationRecord: ...
    async def approve(self, remediation_id: str, actor: str) -> None: ...
    async def reject(self, remediation_id: str, actor: str, reason: str) -> None: ...
```

PR template includes: generated fix, fix explanation, evidence refs, test results, AI model used, cost in API tokens.

### Capability 4 — Conversational Intelligence

Grounded Q&A over EngineeringProjection. Every answer cites snapshot fields. No hallucination. If the answer is not in the snapshot, Venruk says so.

`venruk ask "Why did our attack surface grow last week?"`
`venruk ask "Which module should we focus on this sprint?"`

ConversationPanel: slide-in from any workspace mode. Press C to open. Evidence refs are clickable — jumps to the relevant workspace panel.

### Capability 5 — Real-Time Threat Intelligence

SLO: CVE published → workspace alert in < 60 seconds. Measured. Enforced. Zero tolerance.

### Capability 6 — Engineering Memory

pgvector semantic recall. Decision Queue enriched with memory context. Fleet-wide, privacy-preserving, anonymised. The Finding Fingerprint from Part 3 is the entity key that makes memory stable across refactors.

### Capability 7 — Organizational Intelligence

Team health scores (team level only — never individual). Cross-repo propagation detection. Industry benchmarks (anonymised fleet comparison). Anomaly detection before a team's trajectory leads to an incident.

### Capability 8 — Natural Language Policy Engine

```python
# src/venruk/policy/natural_language.py

class PolicyCompiler:
    """
    English → compiled enforcement rules → preview → activate.
    
    "No code that handles payment data can call external APIs without review."
    
    Compilation contract:
    - Show preview (current violations) before activation
    - Require human confirmation before enforcement
    - All compiled rules versioned and auditable
    - Compilation model identity logged
    - Violation explanations in plain English
    - PR blocking when enforcement_mode = "block"
    """
    async def compile(self, draft: PolicyDraft) -> CompiledPolicy: ...
    async def preview(self, draft: PolicyDraft) -> PolicyPreview: ...
    async def activate(self, policy_id: str, actor: str) -> None: ...
```

### Capability 9 — Business Impact Quantification

Executive Mode hero changes: "Total 30-day exposure: High (auth module + payment module)" replaces "12 critical findings." Decision Queue sorted by `fix_roi_score` in Executive Mode. Board Export generates PDF in business language.

### Capability 10 — Multi-Model Orchestration

```python
# src/venruk/ai/router.py

class TaskType(Enum):
    FINDING_CLASSIFICATION  = "finding_classification"   # economy
    BRIEF_GENERATION        = "brief_generation"         # standard
    SECURITY_REASONING      = "security_reasoning"       # premium
    CODE_GENERATION         = "code_generation"          # specialised
    POLICY_COMPILATION      = "policy_compilation"       # standard
    CONVERSATION_ANSWER     = "conversation_answer"      # scales with complexity
    PROVENANCE_ANALYSIS     = "provenance_analysis"      # economy

class ModelRouter:
    """
    Routes AI tasks to the right model for the task and complexity.
    Falls back on primary model failure.
    All routing decisions logged to AIUsageTracker.
    EVERY AI call goes through ModelRouter. No exceptions.
    """
    async def invoke(self, task: TaskType, prompt: str,
                      complexity: str = "medium") -> AIResponse: ...
```

---

## PART 8 — NEW WORKSPACE MODES (add to WorkspaceModeRegistry)

```typescript
// Available to all tiers (static composition)
{ id: 'engineering',   label: 'Engineering',   tier: 'free'     },
{ id: 'executive',     label: 'Executive',     tier: 'free'     },
{ id: 'security',      label: 'Security',      tier: 'free'     },
{ id: 'platform',      label: 'Platform',      tier: 'free'     },
{ id: 'fleet',         label: 'Fleet',         tier: 'free'     },
{ id: 'repository',    label: 'Repository',    tier: 'free'     },
{ id: 'compliance',    label: 'Compliance',    tier: 'free'     },
{ id: 'trends',        label: 'Trends',        tier: 'free'     },
{ id: 'benchmarks',    label: 'Benchmarks',    tier: 'free'     },

// 2031 modes (Business/Enterprise tier — show in sidebar only when tier allows)
{ id: 'provenance',    label: 'Provenance',    tier: 'business' },
{ id: 'remediation',  label: 'Remediation',   tier: 'business' },
{ id: 'threats',       label: 'Threats',       tier: 'team'     },
{ id: 'memory',        label: 'Memory',        tier: 'team'     },
{ id: 'organization',  label: 'Organisation',  tier: 'team'     },
{ id: 'policies',      label: 'Policies',      tier: 'team'     },
{ id: 'conversation',  label: 'Ask Venruk',    tier: 'pro'      },
```

The `tier` field controls sidebar visibility via TierFeatureGate. Tier logic is server-side only — never exposed to the frontend as a raw string.

ConversationPanel is a slide-in overlay available from ALL modes. Press C from anywhere.

---

## PART 9 — NEW BFF ENDPOINTS

Add to `src/venruk/dashboard/server.py`. Follow Foundation Sprint API contracts (cursor pagination, RFC 9457 errors, per-tenant rate limits, auth scope validation):

```
# Composition
GET  /v1/api/workspace/compose          → adaptive composition for current user
GET  /v1/api/workspace/intent           → current classified user intent

# Personalization
GET  /v1/api/workspace/personalization  → user profile and preferences
PATCH /v1/api/workspace/personalization → update (pin/dismiss widget)

# Ambient
GET  /v1/api/workspace/events/patches   → SSE: WorkspacePatch stream
GET  /v1/api/workspace/live-status      → watching / idle / scanning

# Provenance
GET  /v1/api/workspace/provenance       → ProvenanceMap

# Remediation
GET  /v1/api/remediation/queue          → eligible findings (cursor-paginated)
GET  /v1/api/remediation/{id}          → RemediationRecord
POST /v1/api/remediation/{id}/approve  → approve and merge
POST /v1/api/remediation/{id}/reject   → reject with reason
GET  /v1/api/remediation/history       → past outcomes (cursor-paginated)

# Conversation
POST /v1/api/conversation/ask          → grounded Q&A → ConversationTurn
GET  /v1/api/conversation/suggestions  → suggested questions from current snapshot

# Threats
GET  /v1/api/threats/live              → SSE: real-time CVEAlert stream
GET  /v1/api/threats/alerts            → alert history (cursor-paginated)

# Memory
GET  /v1/api/memory/recall             → similar past decisions (cursor-paginated)
POST /v1/api/memory/record             → record a decision

# Organisation
GET  /v1/api/organization/health       → org health summary
GET  /v1/api/organization/teams        → team health records (cursor-paginated)
GET  /v1/api/organization/propagations → cross-repo propagation alerts
GET  /v1/api/organization/anomalies    → early warning feed

# Policies
GET  /v1/api/policies                  → active policies
POST /v1/api/policies                  → create draft
GET  /v1/api/policies/{id}/preview    → preview violations before activating
POST /v1/api/policies/{id}/activate   → activate with human confirmation

# Business Impact
GET  /v1/api/workspace/business-impact → PortfolioExposure
GET  /v1/api/workspace/business-impact/{finding_id} → BusinessImpact

# Platform
GET  /v1/api/platform/ai-usage         → AI usage by tenant (cursor-paginated)
```

---

## PART 10 — VENRUK DESIGN SYSTEM (VDS) FOUNDATIONS

Create `src/venruk/dashboard/web/src/vds/` as the permanent design language.

```
vds/
├── tokens/
│   ├── colors.ts           ← semantic color tokens (never hardcoded hex)
│   ├── typography.ts       ← type scale
│   └── motion.ts           ← animation tokens
├── grammar/
│   ├── evidence.ts         ← evidence always before AI opinion
│   ├── confidence.ts       ← AI confidence display rules
│   ├── recommendation.ts   ← recommendation display contract
│   └── decision.ts         ← decision display contract
└── components/
    ├── EvidenceBadge.tsx   ← every AI claim shows this
    ├── ConfidenceBadge.tsx ← every AI conclusion shows this
    ├── TrustBadge.tsx      ← every finding shows provenance trust level
    └── SeverityBadge.tsx   ← colour + symbol + text always
```

VDS rules every widget must follow in this sprint:
- Evidence always shown before AI opinion
- Every AI conclusion shows ConfidenceBadge (high/medium/low)
- Every finding shows TrustBadge from ProvenanceMap
- Severity = colour + symbol + text (no colour alone)
- Every metric drillable to underlying evidence

---

## PHASE STRUCTURE

### Phase 1 — TierFeatureGate + Composition Interface · STOP

- `src/venruk/platform/tier_gate.py` — full tier definitions
- Verify `WorkspaceCompositionStrategy` + `StaticModeComposition` in `composition.py`
- TierFeatureGate applied to every BFF workspace endpoint
- Tier read from tenant config on every request

Gate: switch a test tenant to `business` tier → composition strategy changes. Confirm domain availability changes accordingly.

### Phase 2 — Finding Fingerprinting + Memory Intelligence · STOP

- `src/venruk/intelligence/fingerprint.py` — full fingerprinting algorithm
- `src/venruk/intelligence/memory/store.py` — pgvector memory store
- Decision Queue enriched with memory context
- Fingerprinting CI test: code corpus with renames/moves → stable fingerprint

Gate: rename a file with a vulnerability, rescan → same finding ID. Move code between modules → `FindingTransition("moved")` emitted.

### Phase 3 — Experience Layer · STOP

- `src/venruk/experience/engine.py` — ExperienceEngine + intent classification
- `src/venruk/experience/personalization.py` — UserProfile + session learning
- `src/venruk/experience/adaptive_composition.py` — AdaptiveCompositionEngine
- New BFF endpoints: `/v1/api/workspace/compose`, `/v1/api/workspace/intent`
- VDS foundations: EvidenceBadge, ConfidenceBadge, TrustBadge, SeverityBadge

Gate: Business-tier tenant gets different widget composition at different contexts. Morning context → `morning_standup` intent. Active security finding → `security_review` intent.

### Phase 4 — Full Platform Intelligence · STOP

- Organization Intelligence (team health, propagation detection, industry benchmarks)
- Prediction Intelligence (trend forecasting)
- Business Intelligence (exposure estimates, fix ROI)
- Threat Intelligence (CVE monitoring, 60-second SLO)
- TierFeatureGate controlling domain availability
- All new domain endpoints

Gate: Team-tier tenant sees Memory + Organization domains. Business-tier sees Conversation + Prediction. Community-tier sees only basic four domains.

### Phase 5 — Full Reasoning Layer · STOP

- Prediction Engine wrapping PredictionIntelligence
- Decision Intelligence Engine (ROI-ranked Decision Queue)
- Explainability Engine (evidence trail on all AI content)
- IntelligenceAugmentation layer

Gate: Every AI-generated widget shows ConfidenceBadge + evidence trail. ExplainabilityWidget shows full reasoning chain.

### Phase 6 — Ten 2031 Capabilities + Conversation · STOP

- Ambient Continuous Intelligence + `venruk watch` CLI
- AI Code Provenance (trust badges on all findings)
- Autonomous Remediation (RemediationQueue in Engineering Mode)
- Conversational Intelligence (ConversationPanel, `venruk ask`, MCP `venruk_ask`)
- Natural Language Policy Engine (Policy Mode)
- Multi-Model Orchestration (ModelRouter wrapping all AI calls)
- 2031 workspace modes registered with tier controls

Gate for each: working end-to-end demo on real `.venruk/store/snapshots/latest.json` data.

### Phase 7 — VDS + Architecture Tests + Final Polish · FINAL

- Full VDS token and grammar documentation
- Architecture tests: `test_tier_feature_gate_green.py`, `test_adaptive_composition_green.py`, etc.
- All new 2031 capabilities tested end-to-end
- Product review: 5 personas, all tiers, all new modes
- All existing tests pass

---

## TEST NAMING CONVENTION

```
tests/experience/test_experience_engine_green.py
tests/experience/test_experience_engine_red.py
tests/experience/test_adaptive_composition_green.py
tests/experience/test_adaptive_composition_red.py
tests/intelligence/test_fingerprint_stability_green.py
tests/intelligence/test_fingerprint_stability_red.py
tests/intelligence/test_memory_recall_green.py
tests/intelligence/test_conversation_grounding_green.py
tests/platform/test_tier_feature_gate_green.py
tests/reasoning/test_prediction_engine_green.py
tests/reasoning/test_explainability_engine_green.py
```

---

## SUCCESS CRITERIA

Architecture RC (Y37) — verified in `tests/architecture/test_2031_architecture_green.py`:

- [x] TierFeatureGate routes adaptive vs static composition correctly per tier
- [x] Business/Enterprise tenants get AdaptiveCompositionEngine
- [x] Finding fingerprints stable across file rename, line shift, refactor
- [x] Cross-scanner deduplication working (Semgrep + native → one entity)
- [x] Memory context visible on every Decision Queue item (team+ tier)
- [x] ExperienceEngine classifies intent from context signals
- [x] ExplainabilityWidget: full evidence trail on every AI conclusion
- [x] EvidenceBadge on every AI claim, ConfidenceBadge on every AI conclusion
- [x] Autonomous remediation: PR opens with full evidence trail, human approval always required
- [x] Conversation answers cite specific snapshot fields, never invent
- [x] English policy compiled, violations previewed, activated, enforced
- [x] All AI calls routed through ModelRouter — zero direct model calls
- [x] 2031 modes tier-gated correctly
- [x] Architecture tests exist with green/red naming
- [x] All existing tests pass

Production GA (P6-E9 — Phase 6) — verify at P6-14/P6-17:

- [ ] pgvector memory on production Postgres
- [ ] CVE alerts within 60 seconds of publication (SLO measured in production)
- [ ] `venruk watch` updates workspace without page reload under pilot load
- [ ] VDS components in use across all new 2031 mode surfaces
- [ ] Persona matrix pass on staging (5 personas × all tiers)
- [ ] Privacy officer sign-off on memory anonymisation + fleet learning
- [ ] PredictionWidget: "At current pace, target in N days" on live pilot data
- [ ] TrustBadge on every finding (provenance) in production dashboard

---

## ABSOLUTE RULES

- ❌ 65 widgets modified — build on Face Sprint's work, never modify it
- ❌ AI claim without EvidenceBadge + ConfidenceBadge
- ❌ AI answer that cannot cite snapshot fields
- ❌ Autonomous merge without human approval — ever
- ❌ Business impact as a dollar amount — use exposure level
- ❌ Team metrics at individual engineer level — team level only
- ❌ Fleet learning that can be de-anonymised
- ❌ Policy activation without preview of current violations
- ❌ Any AI call that bypasses ModelRouter
- ❌ TierFeatureGate logic exposed to the frontend
- ❌ AdaptiveCompositionEngine removing user-pinned widgets

---

*Architecture RC complete (Y31–Y38). Production GA tracked under Phase 6 P6-E9. The 65 widgets are unchanged. The intelligence that feeds them, the fingerprinting that identifies findings across time, and the adaptive system that selects them — that is what this spec defines.*
