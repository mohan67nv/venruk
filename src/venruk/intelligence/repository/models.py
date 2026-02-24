"""
Repository Intelligence domain models — GA-5A.

All models are immutable frozen dataclasses.  They carry no persistence
structures, no JSON, no filesystem paths.  They are the permanent output
contract of the Repository Intelligence Engine.

Model hierarchy
---------------
RepositoryObservation
    A single factual observation about the repository made by a capability.
    Examples: "42 dead functions detected", "SQL injection pattern at 3 sites"

RepositoryPattern
    A recurring structural or behavioural pattern found across the codebase.
    Examples: "Input validation bypass at API boundary", "Insecure deserialization"

RepositoryInsight
    A synthesized, cross-capability conclusion derived from multiple observations.
    Examples: "Authentication layer is the highest-risk attack surface"

RepositoryRecommendation
    An actionable recommendation derived from observations and insights.
    Priority 1 (highest) to 5 (lowest). Must be linked to at least one
    observation or insight.

RepositoryIntelligenceResult
    The complete output of one RepositoryIntelligenceEngine.run() call.
    Aggregates all observations, patterns, insights, recommendations, and
    per-capability diagnostics.

CapabilityDiagnostics
    Per-capability execution metadata: timing, status, error info.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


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
    PARTIAL = "partial"       # Completed with reduced coverage
    SKIPPED = "skipped"       # Skipped due to prerequisites not met
    FAILED = "failed"         # Error during execution
    NOT_IMPLEMENTED = "not_implemented"  # Future / planned capability


@dataclass(frozen=True)
class RepositoryObservation:
    """
    A single factual observation produced by a RepositoryCapability.

    Observations are the atomic unit of repository intelligence.  They carry
    raw findings from a capability without synthesis or recommendation.

    Fields
    ------
    observation_id:
        Stable identifier.  Should be deterministic: hash(capability_id + key).
    capability_id:
        The ID of the capability that produced this observation.
    kind:
        Broad category (SECURITY, QUALITY, ARCHITECTURE, etc.)
    title:
        Short human-readable summary (≤120 chars).
    description:
        Full description of what was observed.
    severity:
        Optional severity string ("critical", "high", "medium", "low", "info").
    confidence:
        0.0–1.0.  1.0 = certain, 0.0 = speculative.
    affected_files:
        Files relevant to this observation.
    affected_findings:
        Finding IDs from the scan that this observation relates to.
    metadata:
        Capability-specific extra data.  Never contains raw source code.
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


@dataclass(frozen=True)
class RepositoryPattern:
    """
    A recurring structural or behavioural pattern in the codebase.

    Patterns are higher-order observations: they describe something that
    recurs at multiple points rather than a single location.

    Examples
    --------
    - "SQL injection via string concatenation appears at 6 locations"
    - "Unvalidated deserialization in 3 distinct API handlers"
    - "Missing null checks at 14 API entry points"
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


@dataclass(frozen=True)
class RepositoryInsight:
    """
    A synthesized, cross-capability conclusion.

    Insights are derived from multiple observations and patterns.  They
    answer questions like: "What is the most dangerous part of this codebase?"
    or "Where is the highest density of issues?"

    Insights are produced by the engine after all capabilities have run,
    not by individual capabilities.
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


@dataclass(frozen=True)
class RepositoryRecommendation:
    """
    An actionable recommendation produced from observations or insights.

    Priority 1 = highest urgency, 5 = low urgency.
    Every recommendation must be linked to at least one observation or insight.
    """
    recommendation_id: str
    capability_id: str
    title: str
    description: str
    priority: int
    effort: str = "medium"   # "trivial" | "low" | "medium" | "high" | "epic"
    impact: str = "medium"   # "low" | "medium" | "high" | "critical"
    supporting_observation_ids: tuple[str, ...] = ()
    supporting_insight_ids: tuple[str, ...] = ()
    affected_files: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 1 <= self.priority <= 5:
            raise ValueError(f"priority must be 1–5, got {self.priority}")


@dataclass(frozen=True)
class CapabilityDiagnostics:
    """Execution metadata for a single capability run."""
    capability_id: str
    status: CapabilityStatus
    duration_ms: float = 0.0
    observation_count: int = 0
    pattern_count: int = 0
    recommendation_count: int = 0
    error_message: str | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RepositoryIntelligenceMetrics:
    """Aggregate metrics for a complete engine run."""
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


@dataclass(frozen=True)
class RepositoryIntelligenceResult:
    """
    Complete output of one RepositoryIntelligenceEngine.run() call.

    This is the permanent output contract.  All future consumers receive
    this object.  No consumer accesses capability internals directly.

    Fields
    ------
    observations:
        All factual observations from all capabilities, ordered by
        capability then confidence.
    patterns:
        Recurring patterns detected across the codebase.
    insights:
        Synthesized cross-capability conclusions.
    recommendations:
        Actionable recommendations, ordered by priority (1 = highest).
    diagnostics:
        Per-capability execution metadata.
    metrics:
        Aggregate run metrics.
    scan_id:
        The scan_id this result was produced from.
    produced_at:
        UTC timestamp of the engine run.
    engine_version:
        Version of the RepositoryIntelligenceEngine.
    """
    observations: tuple[RepositoryObservation, ...] = ()
    patterns: tuple[RepositoryPattern, ...] = ()
    insights: tuple[RepositoryInsight, ...] = ()
    recommendations: tuple[RepositoryRecommendation, ...] = ()
    diagnostics: tuple[CapabilityDiagnostics, ...] = ()
    metrics: RepositoryIntelligenceMetrics = field(
        default_factory=RepositoryIntelligenceMetrics
    )
    scan_id: str = ""
    produced_at: datetime | None = None
    engine_version: str = "repository-intelligence/1.0"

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
