"""
Repository Intelligence domain models — GA-5A (Platform Contract v2).

All models are immutable frozen dataclasses.  They carry no persistence
structures, no JSON, no filesystem paths.  They are the permanent output
contract of the Repository Intelligence Engine.

Model hierarchy
---------------
RepositoryKnowledgeSnapshot
    Complete provenance record of the exact knowledge state used to produce
    an intelligence result.  Enables full reproducibility of every insight.

RepositoryObservation
    A single factual observation produced by a capability.

RepositoryPattern
    A recurring structural or behavioural pattern across the codebase.

RepositoryInsight
    A synthesized, cross-capability conclusion.

RepositoryRecommendation
    An actionable recommendation (priority 1–5).

CapabilityResult
    Per-capability output bundle: all observations, patterns,
    recommendations, and diagnostics for one capability run.

CapabilityDiagnostics
    Per-capability execution metadata: timing, status, error info.

RepositoryDiagnostics
    Run-level diagnostics: warnings, errors, truncations, completeness.

RepositoryMetrics
    Extended performance metrics for a complete engine run.
    Satisfies the mandatory Performance Review requirement.

RepositoryIntelligenceResult
    Complete output of one RepositoryIntelligenceEngine.run() call.
    Aggregates all outputs plus knowledge_snapshot, capability_results,
    repository_diagnostics, repository_metrics.

Design contracts
----------------
- All models are frozen (immutable after construction).
- No model references a storage backend, filesystem path, or JSON schema.
- All fields default to safe empty values.
- Validation in __post_init__ is minimal and fast.

Trust Review
------------
✓ Auditable     — RepositoryKnowledgeSnapshot captures full provenance
✓ Versioned     — engine_version, store_version, graph_version, policy_version
✓ Reproducible  — knowledge_snapshot enables exact replay
✓ Privacy-aware — no PII fields; metadata is engineering data only
✓ Explainable   — every recommendation links to observations/insights

Performance Review
------------------
All models are plain frozen dataclasses.
Construction: O(1) per model, O(N) for result assembly.
Memory: no cyclic references, no hidden caches.
Serialization: not built in — delegated to store layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


# ── Enums ─────────────────────────────────────────────────────────────────────

class ObservationKind(str, Enum):
    """Broad category of a repository observation."""
    SECURITY = "security"
    QUALITY = "quality"
    ARCHITECTURE = "architecture"
    PERFORMANCE = "performance"
    COMPLIANCE = "compliance"
    DUPLICATION = "duplication"
    DEAD_CODE = "dead_code"
    DEPENDENCY = "dependency"
    PATTERN = "pattern"
    KNOWLEDGE = "knowledge"
    GENERIC = "generic"


class PatternCategory(str, Enum):
    """
    Category of a structural or behavioural pattern.

    Used by RepositoryPatternCapability and future capabilities to classify
    the kind of pattern detected.

    GA-5B adds: NAMING, STRUCTURAL, BEHAVIORAL, ARCHITECTURAL, DEPENDENCY.
    Future GA-5+ epics may add further categories without breaking consumers.
    """
    NAMING = "naming"               # naming inconsistencies, mixed conventions
    STRUCTURAL = "structural"       # repeated class / function shapes
    BEHAVIORAL = "behavioral"       # repeated behavioral contracts
    ARCHITECTURAL = "architectural" # architectural pattern repetition
    DEPENDENCY = "dependency"       # repeated dependency coupling
    KNOWLEDGE = "knowledge"         # knowledge reuse opportunities
    DEAD_CODE = "dead_code"         # unreachable / unused patterns
    GENERIC = "generic"


class PatternSeverity(str, Enum):
    """
    Severity level for a detected pattern.

    Independent from Finding.severity — pattern severity describes the
    *engineering risk* of the pattern, not a security severity.

    CRITICAL: must fix before next release
    HIGH:     should fix in current sprint
    MEDIUM:   should be in backlog
    LOW:      optional improvement
    INFO:     informational only
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass(frozen=True)
class PatternEvidence:
    """
    A single piece of evidence supporting a detected pattern.

    PatternEvidence connects abstract patterns to concrete locations
    in the codebase.  Every RepositoryPattern should carry at least
    one PatternEvidence entry.

    This model is designed to survive future semantic/embedding-backed
    discovery: evidence_type becomes the discriminator for different
    detection mechanisms (structural vs semantic vs embedding-based).

    Trust Review: Auditable, Explainable.
    No hidden heuristics — evidence_type + value + confidence must
    fully explain why the pattern was detected.

    Fields
    ------
    evidence_id:
        Deterministic ID: hash(capability_id + pattern_id + value).
    evidence_type:
        How the evidence was found.
        E.g. "duplicate_rule_id", "utility_name_cluster",
             "naming_convention_mismatch", "factory_name_suffix".
        Future types: "semantic_similarity", "embedding_distance".
    value:
        The actual evidence string (e.g. the repeated name, the rule_id).
    confidence:
        0.0–1.0.  For deterministic structural analysis this is 1.0.
        For future semantic analysis it will reflect similarity score.
    file_path:
        Optional file path where this evidence was observed.
    finding_id:
        Optional ID of the finding that contributed this evidence.
    line_number:
        Optional line number within file_path.
    metadata:
        Capability-specific extra context.  Never contains source code.
    """
    evidence_id: str
    evidence_type: str
    value: str
    confidence: float = 1.0
    file_path: str | None = None
    finding_id: str | None = None
    line_number: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {self.confidence}")


class InsightKind(str, Enum):
    """Broad category of a synthesized insight."""
    RISK = "risk"
    TREND = "trend"
    HOTSPOT = "hotspot"
    OPPORTUNITY = "opportunity"
    ANOMALY = "anomaly"
    SUMMARY = "summary"


class CapabilityStatus(str, Enum):
    """Execution status of a capability run."""
    SUCCESS = "success"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    FAILED = "failed"
    NOT_IMPLEMENTED = "not_implemented"


# ── Knowledge Snapshot ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryKnowledgeSnapshot:
    """
    Complete provenance record of the exact knowledge state that produced
    an intelligence result.

    Purpose: every intelligence recommendation is reproducible.
    A consumer can re-run the engine with identical inputs and get the
    same result by providing the same snapshot.

    Trust Foundation integration (TF-1)
    ------------------------------------
    Satisfies: Provenance pillar, Reproducibility pillar,
               Versioning pillar, Auditability pillar.

    Fields
    ------
    scan_id:
        The scan this result was produced from.
    knowledge_version:
        Schema version of the RepositoryKnowledge contract.
    engine_version:
        Version of the RepositoryIntelligenceEngine.
    store_version:
        Version of the IntelligenceStore backend schema.
    graph_version:
        Version of the code graph, if available.
    graph_hash:
        Deterministic hash of the code graph state.  None if no graph.
    repository_commit:
        Git commit SHA of the analyzed repository.  None if unavailable.
    policy_version:
        Version of the analysis policy applied.  None if no policy.
    prompt_version:
        Version of AI prompts used.  None for non-AI capabilities.
    embedding_version:
        Version of embedding model used.  None for non-embedding capabilities.
    model_version:
        Version of AI/ML model used.  None for non-ML capabilities.
    produced_at:
        UTC timestamp when this snapshot was captured.
    """
    scan_id: str
    knowledge_version: str = "knowledge/1.0"
    engine_version: str = "repository-intelligence/1.0"
    store_version: str | None = None
    graph_version: str | None = None
    graph_hash: str | None = None
    repository_commit: str | None = None
    policy_version: str | None = None
    prompt_version: str | None = None
    embedding_version: str | None = None
    model_version: str | None = None
    produced_at: datetime | None = None
    # ── Capability execution tracking (GA-5B) ─────────────────────────────────
    # Records which capabilities ran and their versions at snapshot time.
    # Enables reproducibility audit: given the same scan_id + capability
    # versions, the same result can be reproduced deterministically.
    # parallel ordering: executed_capability_ids[i] maps to
    # executed_capability_versions[i] (same length).
    executed_capability_ids: tuple[str, ...] = ()
    executed_capability_versions: tuple[str, ...] = ()
    # ── DNA provenance (GA-5C) — additive, backward compatible ─────────────────
    dna_version: str | None = None          # e.g. "dna/1.0"; None if not generated
    dna_generated_at: datetime | None = None  # UTC timestamp of DNA generation

    def is_reproducible(self) -> bool:
        """Return True when sufficient provenance exists to replay the run."""
        return self.scan_id != "" and self.engine_version != ""

    def compliance_fields(self) -> dict[str, Any]:
        """Return fields relevant to audit/compliance export (GDPR, SOC2)."""
        return {
            "scan_id": self.scan_id,
            "knowledge_version": self.knowledge_version,
            "engine_version": self.engine_version,
            "store_version": self.store_version,
            "repository_commit": self.repository_commit,
            "policy_version": self.policy_version,
            "produced_at": self.produced_at.isoformat() if self.produced_at else None,
        }


# ── Observation ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryObservation:
    """
    A single factual observation produced by a RepositoryCapability.

    Performance: O(1) construction. No filesystem access. No JSON.
    Memory: constant per observation; tuple fields avoid list mutation.
    """
    observation_id: str
    capability_id: str
    kind: ObservationKind
    title: str
    description: str
    severity: str = "info"
    confidence: float = 1.0
    affected_files: tuple[str, ...] = ()
    affected_findings: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {self.confidence}")


# ── Pattern ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryPattern:
    """
    A recurring structural or behavioural pattern in the codebase.

    Performance: O(1) construction.
    """
    pattern_id: str
    capability_id: str
    kind: ObservationKind
    name: str
    description: str
    occurrence_count: int
    confidence: float = 1.0
    example_files: tuple[str, ...] = ()
    related_observation_ids: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.occurrence_count < 0:
            raise ValueError("occurrence_count must be >= 0")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {self.confidence}")


# ── Insight ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryInsight:
    """
    A synthesized, cross-capability conclusion.

    Insights are produced by the engine synthesizer after all capabilities
    have run.  They derive from multiple observations and patterns.
    """
    insight_id: str
    kind: InsightKind
    title: str
    description: str
    confidence: float = 1.0
    supporting_observation_ids: tuple[str, ...] = ()
    supporting_pattern_ids: tuple[str, ...] = ()
    affected_files: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {self.confidence}")


# ── Recommendation ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryRecommendation:
    """
    An actionable recommendation.

    Priority 1 = highest urgency, 5 = lowest urgency.
    Every recommendation should link to at least one observation or insight.
    """
    recommendation_id: str
    capability_id: str
    title: str
    description: str
    priority: int
    effort: str = "medium"
    impact: str = "medium"
    supporting_observation_ids: tuple[str, ...] = ()
    supporting_insight_ids: tuple[str, ...] = ()
    affected_files: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 1 <= self.priority <= 5:
            raise ValueError(f"priority must be 1–5, got {self.priority}")


# ── Capability execution models ───────────────────────────────────────────────

@dataclass(frozen=True)
class CapabilityDiagnostics:
    """Per-capability execution metadata."""
    capability_id: str
    status: CapabilityStatus
    duration_ms: float = 0.0
    observation_count: int = 0
    pattern_count: int = 0
    recommendation_count: int = 0
    error_message: str | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class CapabilityResult:
    """
    Complete output bundle from one RepositoryCapability.run() call.

    Groups all outputs from a single capability together so consumers
    can inspect per-capability results without scanning the full result.

    Performance: O(1) construction. Holds references, not copies.
    """
    capability_id: str
    status: CapabilityStatus
    observations: tuple[RepositoryObservation, ...] = ()
    patterns: tuple[RepositoryPattern, ...] = ()
    recommendations: tuple[RepositoryRecommendation, ...] = ()
    diagnostics: CapabilityDiagnostics | None = None

    @property
    def total_outputs(self) -> int:
        return len(self.observations) + len(self.patterns) + len(self.recommendations)

    @property
    def succeeded(self) -> bool:
        return self.status == CapabilityStatus.SUCCESS


# ── Run-level diagnostics ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryDiagnostics:
    """
    Run-level diagnostics for a complete engine execution.

    Distinct from CapabilityDiagnostics (per-capability) — this captures
    the health of the entire engine run.

    Trust Review: Auditable, Explainable.
    """
    analysis_complete: bool = True
    truncated: bool = False
    truncation_reason: str | None = None
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    capabilities_failed: tuple[str, ...] = ()
    capabilities_skipped: tuple[str, ...] = ()

    @property
    def is_healthy(self) -> bool:
        return self.analysis_complete and not self.truncated and not self.errors


# ── Extended performance metrics ───────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryMetrics:
    """
    Extended performance metrics for a complete engine run.

    Satisfies the mandatory **Performance Review** requirement:
    every engine must document and expose its resource usage.

    Fields
    ------
    total_observations / total_patterns / total_insights / total_recommendations:
        Output counts.
    capabilities_run / succeeded / skipped / failed:
        Capability execution accounting.
    total_duration_ms:
        Wall-clock time from engine.run() entry to result construction.
    findings_analyzed:
        Number of findings processed across all capabilities.
    peak_memory_bytes:
        Estimated peak memory during the run (0 if not instrumented).
    index_hits / index_misses:
        Query engine index cache statistics.  Used to detect inefficiency.
    serialization_calls:
        Number of serialization/deserialization operations triggered.
    disk_reads / disk_writes:
        I/O operations (0 if not instrumented).

    Performance Review compliance
    ------------------------------
    Time complexity:  O(C × F) where C=capabilities, F=findings.
    Memory complexity: O(O + P + R + I) — output objects only.
    Disk I/O:  zero during run (all reads happen before engine.run()).
    Cache strategy: indexes pre-built in RepositoryQueryEngine (GA-4D).
    Streaming: not applicable at result level (full result returned).
    Lazy loading: capabilities can use knowledge.engine lazily.
    Parallelization: reserved — capabilities currently run serially.
    Incremental: reserved — full scan required in GA-5A.
    """
    total_observations: int = 0
    total_patterns: int = 0
    total_insights: int = 0
    total_recommendations: int = 0
    capabilities_run: int = 0
    capabilities_succeeded: int = 0
    capabilities_skipped: int = 0
    capabilities_failed: int = 0
    total_duration_ms: float = 0.0
    findings_analyzed: int = 0
    peak_memory_bytes: int = 0
    index_hits: int = 0
    index_misses: int = 0
    serialization_calls: int = 0
    disk_reads: int = 0
    disk_writes: int = 0
    # ── Pattern Engine metrics (GA-5B) — additive, backward compatible ────────
    duplicate_candidates: int = 0       # findings with same rule_id in 3+ files
    utility_clusters: int = 0           # utility/helper file clusters detected
    architectural_patterns: int = 0     # architectural pattern occurrences
    naming_consistency_score: float = 1.0  # 0.0 (chaotic) to 1.0 (consistent)
    # ── DNA Engine metrics (GA-5C) — additive, backward compatible ─────────────
    dna_generation_time_ms: float = 0.0     # wall-clock time to generate DNA
    dna_characteristics_count: int = 0      # number of DNACharacteristics produced
    dna_confidence_score: float = 0.0       # composite confidence 0.0-1.0

    @property
    def success_rate(self) -> float:
        if self.capabilities_run == 0:
            return 1.0
        return self.capabilities_succeeded / self.capabilities_run

    @property
    def output_density(self) -> float:
        """Average observations+patterns per successful capability."""
        if self.capabilities_succeeded == 0:
            return 0.0
        return (self.total_observations + self.total_patterns) / self.capabilities_succeeded


# Legacy alias — RepositoryIntelligenceMetrics kept for GA-5A backward compat
RepositoryIntelligenceMetrics = RepositoryMetrics


# ── Intelligence Result ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryIntelligenceResult:
    """
    Complete output of one RepositoryIntelligenceEngine.run() call.

    This is the **permanent output contract**.  All future consumers receive
    this object.  No consumer accesses capability internals directly.

    New in Platform Contract v2
    ---------------------------
    knowledge_snapshot:
        Full provenance of the knowledge state.  Enables reproducibility.
    capability_results:
        Per-capability output bundles for detailed inspection.
    repository_diagnostics:
        Run-level health report.
    repository_metrics:
        Extended performance metrics (replaces legacy metrics field).

    Performance
    -----------
    Construction: O(N) where N = total outputs.
    Query methods: O(k) where k = matching items.
    Memory: no caching; all fields are plain tuples/dataclasses.
    """
    observations: tuple[RepositoryObservation, ...] = ()
    patterns: tuple[RepositoryPattern, ...] = ()
    insights: tuple[RepositoryInsight, ...] = ()
    recommendations: tuple[RepositoryRecommendation, ...] = ()
    diagnostics: tuple[CapabilityDiagnostics, ...] = ()
    capability_results: tuple[CapabilityResult, ...] = ()
    knowledge_snapshot: RepositoryKnowledgeSnapshot | None = None
    repository_diagnostics: RepositoryDiagnostics = field(
        default_factory=RepositoryDiagnostics
    )
    repository_metrics: RepositoryMetrics = field(
        default_factory=RepositoryMetrics
    )
    scan_id: str = ""
    produced_at: datetime | None = None
    engine_version: str = "repository-intelligence/1.0"

    # Legacy alias kept for backward compat with GA-5A v1 tests
    @property
    def metrics(self) -> RepositoryMetrics:
        return self.repository_metrics

    @property
    def is_empty(self) -> bool:
        return (len(self.observations) == 0 and len(self.patterns) == 0
                and len(self.insights) == 0)

    def observations_by_kind(self, kind: ObservationKind) -> list[RepositoryObservation]:
        return [o for o in self.observations if o.kind == kind]

    def recommendations_by_priority(self) -> list[RepositoryRecommendation]:
        return sorted(self.recommendations, key=lambda r: r.priority)

    def top_recommendations(self, n: int = 5) -> list[RepositoryRecommendation]:
        return self.recommendations_by_priority()[:n]

    def capability_result_for(self, capability_id: str) -> CapabilityResult | None:
        for cr in self.capability_results:
            if cr.capability_id == capability_id:
                return cr
        return None
