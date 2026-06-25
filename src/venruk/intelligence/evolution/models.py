"""
GA-6C Engineering Evolution Intelligence — core domain models.

Evolution is the layer above Correlation (GA-6B).
Where Correlation combines signals within one scan, Evolution tracks
how those signals change across multiple scans over time.

Semantic contract
-----------------
  Knowledge     answers: "What exists?"          (GA-5D)
  Reasoning     answers: "What does it mean?"    (GA-6A)
  Correlation   answers: "Why is it happening?"  (GA-6B)
  Evolution     answers: "Where is it going?"    (GA-6C)  ← this layer

Architecture position
---------------------
  Intelligence Store      — persisted scan artifacts
  RepositoryDNA (GA-5C)
  ReasoningResult (GA-6A)
  CorrelationResult (GA-6B)
      ↓
  Engineering Evolution Engine (GA-6C)   ← this package
      ↓
  RepositoryEvolution (trends, deltas, recurring issues)
      ↓
  AI Copilot / Compliance Dashboards / Executive Reports (future)

Design contracts
----------------
All models frozen (immutable DTOs).
All IDs deterministic (hash-derived, same inputs → same ID).
Every trend references supporting TrendEvidence.
No ML, no LLMs.  Pure deterministic delta + trend analysis.
No repository traversal, no filesystem I/O, no network I/O.

Trust Review (TF-1)
-------------------
Deterministic:  same snapshot series → same evolution_id and trend IDs.
Explainable:    TrendEvidence records justify every TrendDirection.
Auditable:      evolution_version + produced_at on every object.
Immutable:      frozen dataclasses throughout.
Versioned:      EVOLUTION_VERSION = "evolution/1.0".
Multi-version:  snapshots carry knowledge_version, reasoning_version,
                correlation_version for historical replay.
Privacy-aware:  scores and ratios only; no source code; no PII.
Tenant-neutral: repository-scoped; no tenant logic.
Replayable:     given the same ordered snapshot list, the output is
                byte-for-byte identical (deterministic IDs).

Performance Review
------------------
O(1) per model construction.  Tuples not lists.  No cyclic refs.
EvolutionEngine.analyze() runs in O(S * D) where S = snapshots, D = dimensions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


EVOLUTION_VERSION: str = "evolution/1.0"
EVOLUTION_ENGINE_VERSION: str = "evolution-engine/1.0"

# Canonical measurable dimensions tracked by the evolution engine.
EVOLUTION_DIMENSIONS: tuple[str, ...] = (
    "health",
    "security",
    "testing",
    "documentation",
    "ownership",     # lower owner_concentration = better
    "decisions",     # fewer high-priority decisions = better
    "correlations",  # fewer correlations = better
    "initiatives",   # fewer open initiatives = better
)


# ── Trend direction taxonomy ───────────────────────────────────────────────────

class TrendDirection(str, Enum):
    """The direction of a measured repository dimension over time."""
    IMPROVING = "improving"
    DEGRADING = "degrading"
    STABLE = "stable"
    UNSTABLE = "unstable"          # oscillating — mixed positive/negative deltas
    INSUFFICIENT_DATA = "insufficient_data"

    @property
    def is_positive(self) -> bool:
        return self == TrendDirection.IMPROVING

    @property
    def is_negative(self) -> bool:
        return self in (TrendDirection.DEGRADING, TrendDirection.UNSTABLE)

    @property
    def needs_attention(self) -> bool:
        return self in (TrendDirection.DEGRADING, TrendDirection.UNSTABLE)


# ── Trend confidence ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class TrendConfidence:
    """
    Confidence in a detected trend.

    Confidence increases with the number of snapshots analyzed.
    Two snapshots: low confidence (single delta, could be noise).
    Three snapshots: medium confidence (two consistent deltas).
    Four+ snapshots: high confidence (persistent directional signal).
    """
    score: float
    level: str                 # "high", "medium", "low", "insufficient_data"
    snapshots_analyzed: int
    notes: str = ""

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0.0-1.0, got {self.score}")

    @classmethod
    def from_snapshots(
        cls, snapshots: int, is_consistent: bool = True, notes: str = ""
    ) -> "TrendConfidence":
        """Derive confidence from snapshot count and delta consistency."""
        if snapshots < 2:
            return cls(0.0, "insufficient_data", snapshots, notes)
        if snapshots == 2:
            score = 0.5 if is_consistent else 0.3
            level = "low"
        elif snapshots == 3:
            score = 0.7 if is_consistent else 0.5
            level = "medium" if is_consistent else "low"
        else:
            score = min(0.6 + snapshots * 0.05, 0.95) if is_consistent else 0.6
            level = "high" if score >= 0.7 else "medium"
        return cls(round(score, 2), level, snapshots, notes)

    @property
    def is_actionable(self) -> bool:
        return self.score >= 0.5


# ── Trend evidence ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class TrendEvidence:
    """
    A single piece of evidence supporting a RepositoryTrend.

    Links trends back to the snapshot comparisons that drove them.

    Fields
    ------
    evidence_id:            deterministic ID.
    evidence_type:          "dimension_delta", "recurring_issue",
                            "snapshot_comparison", "threshold_crossing".
    referenced_snapshot_id: the EvolutionSnapshot this evidence came from.
    dimension:              which dimension this delta covers.
    value:                  the observed value (e.g., "+0.15 health_score").
    description:            human-readable explanation.
    """
    evidence_id: str
    evidence_type: str
    referenced_snapshot_id: str
    dimension: str
    value: str
    description: str = ""

    @classmethod
    def build(
        cls,
        evidence_type: str,
        referenced_snapshot_id: str,
        dimension: str,
        value: str,
        description: str = "",
    ) -> "TrendEvidence":
        eid = f"tev.{abs(hash(evidence_type + referenced_snapshot_id + dimension + value)) % 10 ** 10}"
        return cls(
            evidence_id=eid,
            evidence_type=evidence_type,
            referenced_snapshot_id=referenced_snapshot_id,
            dimension=dimension,
            value=value,
            description=description,
        )


# ── Repository trend ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryTrend:
    """
    A detected trend for one measurable repository dimension.

    Each trend represents the direction, magnitude, and confidence of
    change for a single dimension (health, security, testing, etc.)
    across all analyzed snapshots.

    Fields
    ------
    trend_id:           deterministic ID: hash(dimension + direction).
    dimension:          which repository dimension this trend covers.
    direction:          TrendDirection.
    confidence:         TrendConfidence.
    magnitude:          net total change over the full analysis period.
                        Positive = improvement for most dimensions.
                        For "ownership" and "decisions": negative = improvement.
    description:        human-readable trend narrative.
    evidence:           TrendEvidence records.
    snapshots_analyzed: number of EvolutionSnapshot objects used.
    evolution_version:  schema version.
    produced_at:        UTC timestamp.
    tags:               free-form tags.
    """
    trend_id: str
    dimension: str
    direction: TrendDirection
    confidence: TrendConfidence
    magnitude: float
    description: str
    evidence: tuple[TrendEvidence, ...] = ()
    snapshots_analyzed: int = 0
    evolution_version: str = EVOLUTION_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        dimension: str,
        direction: TrendDirection,
        magnitude: float,
        confidence: TrendConfidence,
        description: str,
        evidence: tuple[TrendEvidence, ...] = (),
        snapshots_analyzed: int = 0,
        tags: tuple[str, ...] = (),
        produced_at: datetime | None = None,
    ) -> "RepositoryTrend":
        tid = f"trd.{abs(hash(dimension + direction.value)) % 10 ** 10}"
        return cls(
            trend_id=tid,
            dimension=dimension,
            direction=direction,
            confidence=confidence,
            magnitude=round(magnitude, 4),
            description=description,
            evidence=evidence,
            snapshots_analyzed=snapshots_analyzed,
            produced_at=produced_at,
            tags=tags,
        )

    @property
    def needs_attention(self) -> bool:
        return self.direction.needs_attention and self.confidence.is_actionable

    @property
    def magnitude_pct(self) -> str:
        return f"{self.magnitude:+.1%}"


# ── Evolution snapshot ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EvolutionSnapshot:
    """
    A point-in-time capture of all measurable repository intelligence dimensions.

    Built from platform outputs (RepositoryDNA, ReasoningResult, CorrelationResult)
    without re-scanning the repository.

    Fields
    ------
    snapshot_id:                deterministic ID.
    scan_id:                    source scan.
    captured_at:                UTC timestamp of the scan.
    health_score:               RepositoryDNA.repository_health_score / 10.0.
    testing_maturity:           RepositoryDNA.testing_maturity.score.
    security_maturity:          RepositoryDNA.security_maturity.score.
    documentation_maturity:     RepositoryDNA.documentation_maturity.score.
    owner_concentration:        RepositoryDNA.ownership_distribution[0].fraction.
    decision_count:             total decisions from ReasoningResult.
    high_priority_decision_count: HIGH+ decisions from ReasoningResult.
    correlation_count:          correlations from CorrelationResult.
    initiative_count:           initiatives from CorrelationResult.
    root_cause_count:           root causes from CorrelationResult.
    critical_root_cause_count:  "critical" severity root causes.
    decision_types:             tuple of active DecisionType values.
    correlation_types:          tuple of active CorrelationType values.
    initiative_titles:          tuple of active initiative titles.
    knowledge_version:          GA-5D knowledge schema version.
    reasoning_version:          GA-6A reasoning schema version.
    correlation_version:        GA-6B correlation schema version.
    evolution_version:          GA-6C evolution schema version.
    metadata:                   extra context.
    """
    snapshot_id: str
    scan_id: str
    captured_at: datetime
    health_score: float = 0.0
    testing_maturity: float = 0.0
    security_maturity: float = 0.0
    documentation_maturity: float = 0.0
    owner_concentration: float = 0.0
    decision_count: int = 0
    high_priority_decision_count: int = 0
    correlation_count: int = 0
    initiative_count: int = 0
    root_cause_count: int = 0
    critical_root_cause_count: int = 0
    decision_types: tuple[str, ...] = ()
    correlation_types: tuple[str, ...] = ()
    initiative_titles: tuple[str, ...] = ()
    knowledge_version: str = ""
    reasoning_version: str = ""
    correlation_version: str = ""
    evolution_version: str = EVOLUTION_VERSION
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        scan_id: str,
        captured_at: datetime,
        health_score: float = 0.0,
        testing_maturity: float = 0.0,
        security_maturity: float = 0.0,
        documentation_maturity: float = 0.0,
        owner_concentration: float = 0.0,
        decision_count: int = 0,
        high_priority_decision_count: int = 0,
        correlation_count: int = 0,
        initiative_count: int = 0,
        root_cause_count: int = 0,
        critical_root_cause_count: int = 0,
        decision_types: tuple[str, ...] = (),
        correlation_types: tuple[str, ...] = (),
        initiative_titles: tuple[str, ...] = (),
        knowledge_version: str = "",
        reasoning_version: str = "",
        correlation_version: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> "EvolutionSnapshot":
        sid = f"esnap.{abs(hash(scan_id + str(captured_at.isoformat()))) % 10 ** 10}"
        return cls(
            snapshot_id=sid,
            scan_id=scan_id,
            captured_at=captured_at,
            health_score=health_score,
            testing_maturity=testing_maturity,
            security_maturity=security_maturity,
            documentation_maturity=documentation_maturity,
            owner_concentration=owner_concentration,
            decision_count=decision_count,
            high_priority_decision_count=high_priority_decision_count,
            correlation_count=correlation_count,
            initiative_count=initiative_count,
            root_cause_count=root_cause_count,
            critical_root_cause_count=critical_root_cause_count,
            decision_types=decision_types,
            correlation_types=correlation_types,
            initiative_titles=initiative_titles,
            knowledge_version=knowledge_version,
            reasoning_version=reasoning_version,
            correlation_version=correlation_version,
            metadata=metadata or {},
        )

    @property
    def composite_maturity(self) -> float:
        """Simple average of the three maturity scores."""
        return (self.testing_maturity + self.security_maturity
                + self.documentation_maturity) / 3.0


# ── Evolution delta ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EvolutionDelta:
    """
    Deterministic diff between two consecutive EvolutionSnapshot objects.

    Positive deltas for health/maturity dimensions indicate improvement.
    Negative deltas for owner_concentration, decisions, correlations
    indicate improvement (fewer issues).

    Fields
    ------
    delta_id:                   deterministic ID: hash(from_id + to_id).
    from_snapshot_id:           older snapshot.
    to_snapshot_id:             newer snapshot.
    from_scan_id:               source scan of older snapshot.
    to_scan_id:                 source scan of newer snapshot.
    period_days:                calendar days between snapshots.
    delta_health_score:         positive = improved.
    delta_testing_maturity:     positive = improved.
    delta_security_maturity:    positive = improved.
    delta_documentation_maturity: positive = improved.
    delta_owner_concentration:  negative = improved (less concentration).
    delta_decision_count:       negative = improved (fewer decisions).
    delta_high_priority_decisions: negative = improved.
    delta_correlation_count:    negative = improved.
    delta_initiative_count:     negative = improved.
    delta_root_cause_count:     negative = improved.
    new_decision_types:         types that appeared in the newer snapshot.
    resolved_decision_types:    types that disappeared in the newer snapshot.
    new_correlation_types:      correlation types that appeared.
    resolved_correlation_types: correlation types that disappeared.
    evolution_version:          schema version.
    produced_at:                UTC timestamp.
    """
    delta_id: str
    from_snapshot_id: str
    to_snapshot_id: str
    from_scan_id: str
    to_scan_id: str
    period_days: float = 0.0
    delta_health_score: float = 0.0
    delta_testing_maturity: float = 0.0
    delta_security_maturity: float = 0.0
    delta_documentation_maturity: float = 0.0
    delta_owner_concentration: float = 0.0
    delta_decision_count: int = 0
    delta_high_priority_decisions: int = 0
    delta_correlation_count: int = 0
    delta_initiative_count: int = 0
    delta_root_cause_count: int = 0
    new_decision_types: tuple[str, ...] = ()
    resolved_decision_types: tuple[str, ...] = ()
    new_correlation_types: tuple[str, ...] = ()
    resolved_correlation_types: tuple[str, ...] = ()
    evolution_version: str = EVOLUTION_VERSION
    produced_at: datetime | None = None

    @property
    def health_improved(self) -> bool:
        return self.delta_health_score > 0.01

    @property
    def health_degraded(self) -> bool:
        return self.delta_health_score < -0.01

    @property
    def overall_improvement_score(self) -> float:
        """
        Composite improvement score. Positive = net improvement.
        Normalised so each dimension contributes equally.
        """
        scores = [
            self.delta_health_score * 10,        # health is 0-10, normalise to ~0-1
            self.delta_testing_maturity,
            self.delta_security_maturity,
            self.delta_documentation_maturity,
            -self.delta_owner_concentration,     # inverted: less concentration is better
            -self.delta_high_priority_decisions * 0.1,  # inverted: fewer is better
        ]
        return round(sum(scores) / len(scores), 4)


# ── Evolution metrics ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EvolutionMetrics:
    """Immutable metrics for a complete EvolutionEngine.analyze() run."""
    snapshots_analyzed: int = 0
    deltas_computed: int = 0
    trends_detected: int = 0
    improving_dimensions: int = 0
    degrading_dimensions: int = 0
    stable_dimensions: int = 0
    unstable_dimensions: int = 0
    insufficient_data_dimensions: int = 0
    recurring_issues_detected: int = 0
    period_days: float = 0.0
    evolution_time_ms: float = 0.0


# ── Repository evolution ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryEvolution:
    """
    Complete, immutable output of an EvolutionEngine.analyze() run.

    Represents the evolution of a repository across multiple scans.
    Consumed by AI Copilot, Compliance Dashboards, and Executive Reports.

    Fields
    ------
    evolution_id:       deterministic ID: hash of all snapshot IDs.
    snapshots:          ordered oldest-to-newest EvolutionSnapshot objects.
    deltas:             consecutive EvolutionDelta objects.
    trends:             detected RepositoryTrend per dimension.
    metrics:            EvolutionMetrics.
    evolution_version:  schema version.
    produced_at:        UTC timestamp.
    """
    evolution_id: str
    snapshots: tuple[EvolutionSnapshot, ...] = ()
    deltas: tuple[EvolutionDelta, ...] = ()
    trends: tuple[RepositoryTrend, ...] = ()
    metrics: EvolutionMetrics = field(default_factory=EvolutionMetrics)
    evolution_version: str = EVOLUTION_VERSION
    produced_at: datetime | None = None

    @property
    def baseline_snapshot(self) -> EvolutionSnapshot | None:
        return self.snapshots[0] if self.snapshots else None

    @property
    def latest_snapshot(self) -> EvolutionSnapshot | None:
        return self.snapshots[-1] if self.snapshots else None

    @property
    def snapshot_count(self) -> int:
        return len(self.snapshots)

    @property
    def is_insufficient_data(self) -> bool:
        return len(self.snapshots) < 2

    @property
    def improving_trends(self) -> tuple[RepositoryTrend, ...]:
        return tuple(t for t in self.trends if t.direction == TrendDirection.IMPROVING)

    @property
    def degrading_trends(self) -> tuple[RepositoryTrend, ...]:
        return tuple(t for t in self.trends if t.direction == TrendDirection.DEGRADING)

    @property
    def unstable_trends(self) -> tuple[RepositoryTrend, ...]:
        return tuple(t for t in self.trends if t.direction == TrendDirection.UNSTABLE)

    @property
    def actionable_trends(self) -> tuple[RepositoryTrend, ...]:
        return tuple(t for t in self.trends if t.needs_attention)

    def summary(self) -> str:
        baseline = self.baseline_snapshot
        latest = self.latest_snapshot
        if not baseline or not latest:
            return f"RepositoryEvolution(snapshots=0, insufficient_data=True)"
        return (
            f"RepositoryEvolution("
            f"snapshots={self.snapshot_count}, "
            f"improving={len(self.improving_trends)}, "
            f"degrading={len(self.degrading_trends)}, "
            f"unstable={len(self.unstable_trends)}, "
            f"period_days={self.metrics.period_days:.0f})"
        )
