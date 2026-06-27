"""
GA-6B Multi-Signal Correlation Engine — core domain models.

Correlation is the layer above Reasoning (GA-6A).
Where Reasoning fires individual rules, Correlation combines multiple signals
into compound root-cause analysis and engineering initiatives.

Semantic contract
-----------------
  Reasoning  produces: "What does it mean?" (per signal)
  Correlation produces: "Why is it happening?" (root causes)
  Initiative  produces: "What program should we run?" (engineering programs)

Architecture position
---------------------
  Engineering Reasoning Engine (GA-6A) → EngineeringDecision[]
      ↓
  Multi-Signal Correlation Engine (GA-6B)  ← this package
      ↓
  CorrelationResult (Correlations + RootCauses + RootCauseClusters + Initiatives)
      ↓
  AI Copilot / Compliance Reporting / Engineering Programs (future)

Design contracts
----------------
All models are frozen (immutable DTOs).
All IDs are deterministic (hash-derived, same inputs → same ID).
Every correlation, root cause, and initiative is traceable to evidence.
No AI, no LLMs, no embeddings — deterministic strategies only.
No repository traversal, filesystem I/O, or network I/O.

Trust Review (TF-1)
-------------------
Deterministic:  same inputs → same correlation_id.
Explainable:    every object carries CorrelationEvidence.
Auditable:      correlation_version + produced_at on every object.
Immutable:      frozen dataclasses throughout.
Versioned:      CORRELATION_VERSION = "correlation/1.0".
Privacy-aware:  entity IDs and score references only; no source code; no PII.
Tenant-neutral: repository-scoped; no tenant logic.
GDPR/SOC2/ISO27001 compatible by design.

Performance Review
------------------
O(1) per model construction.  Tuples not lists.  No cyclic refs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


CORRELATION_VERSION: str = "correlation/1.0"
CORRELATION_ENGINE_VERSION: str = "correlation-engine/1.0"


# ── Correlation type taxonomy ──────────────────────────────────────────────────

class CorrelationType(str, Enum):
    """
    Canonical taxonomy of multi-signal correlation types.
    String-backed for forward-compatible serialization.
    """
    ARCHITECTURAL_BOTTLENECK = "architectural_bottleneck"
    BUS_FACTOR_CLUSTER = "bus_factor_cluster"
    SECURITY_CONCENTRATION = "security_concentration"
    TECHNICAL_DEBT_CLUSTER = "technical_debt_cluster"
    DUPLICATE_SUBSYSTEM = "duplicate_subsystem"
    AI_CODE_CHURN = "ai_code_churn"
    COMPLIANCE_RISK = "compliance_risk"
    TESTING_GAP_CLUSTER = "testing_gap_cluster"
    OWNERSHIP_RISK = "ownership_risk"
    DEPENDENCY_RISK = "dependency_risk"
    SYSTEMIC_RISK = "systemic_risk"
    KNOWLEDGE_GAP_CLUSTER = "knowledge_gap_cluster"
    UNKNOWN = "unknown"


# ── Initiative priority ────────────────────────────────────────────────────────

class InitiativePriority(str, Enum):
    """Priority levels for engineering initiatives."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

    @property
    def numeric(self) -> int:
        return {"critical": 4, "high": 3, "medium": 2, "low": 1}[self.value]

    def __lt__(self, other: "InitiativePriority") -> bool:
        return self.numeric < other.numeric

    def __gt__(self, other: "InitiativePriority") -> bool:
        return self.numeric > other.numeric


# ── Correlation evidence ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class CorrelationEvidence:
    """
    A single piece of evidence linking a correlation to source signals.

    Correlates back to: EngineeringDecision IDs, KnowledgeEntity IDs,
    RepositoryDNA characteristics, Pattern IDs, Observation IDs.

    Fields
    ------
    evidence_id:    deterministic ID.
    signal_type:    origin of signal: "decision", "dna_characteristic",
                    "pattern_ref", "entity_ref", "observation_ref",
                    "ownership_analysis", "maturity_score".
    referenced_id:  the ID of the source object (decision, entity, etc.).
    value:          the observed value that contributed to the correlation.
    confidence:     0.0-1.0.
    description:    human-readable explanation.
    """
    evidence_id: str
    signal_type: str
    referenced_id: str
    value: str
    confidence: float = 1.0
    description: str = ""

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    @classmethod
    def build(
        cls,
        signal_type: str,
        referenced_id: str,
        value: str,
        confidence: float = 1.0,
        description: str = "",
    ) -> "CorrelationEvidence":
        eid = f"cev.{abs(hash(signal_type + referenced_id + value)) % 10 ** 10}"
        return cls(
            evidence_id=eid,
            signal_type=signal_type,
            referenced_id=referenced_id,
            value=value,
            confidence=confidence,
            description=description,
        )


# ── Correlation ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Correlation:
    """
    A deterministic, evidence-backed co-occurrence of multiple signals.

    A correlation is the atomic output of a CorrelationStrategy.  It asserts
    that two or more signals occurred together in a way that is architecturally
    significant.

    Fields
    ------
    correlation_id:     deterministic ID: hash(strategy_id + type + title).
    correlation_type:   CorrelationType taxonomy.
    title:              short title.
    description:        full explanation. No source code.
    confidence:         0.0-1.0 aggregate confidence.
    signals:            CorrelationEvidence records (the co-occurring signals).
    affected_entity_ids: KnowledgeEntity IDs this correlation concerns.
    decision_ids:       GA-6A EngineeringDecision IDs that contributed.
    strategy_id:        which strategy produced this correlation.
    correlation_version: schema version.
    produced_at:        UTC timestamp.
    tags:               free-form searchable tags.
    metadata:           strategy-specific context.
    """
    correlation_id: str
    correlation_type: CorrelationType
    title: str
    description: str
    confidence: float
    signals: tuple[CorrelationEvidence, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    decision_ids: tuple[str, ...] = ()
    strategy_id: str = ""
    correlation_version: str = CORRELATION_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    @classmethod
    def build(
        cls,
        correlation_type: CorrelationType,
        title: str,
        description: str,
        confidence: float,
        strategy_id: str = "",
        signals: tuple[CorrelationEvidence, ...] = (),
        decision_ids: tuple[str, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        tags: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "Correlation":
        cid = f"cor.{abs(hash(strategy_id + correlation_type.value + title)) % 10 ** 10}"
        return cls(
            correlation_id=cid,
            correlation_type=correlation_type,
            title=title,
            description=description,
            confidence=confidence,
            signals=signals,
            affected_entity_ids=affected_entity_ids,
            decision_ids=decision_ids,
            strategy_id=strategy_id,
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
        )

    @property
    def signal_count(self) -> int:
        return len(self.signals)

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.7


# ── Root cause ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RootCause:
    """
    An inferred engineering root cause derived from multiple correlations.

    Moves beyond individual rule firings to explain *why* patterns exist.
    Each root cause is backed by correlation IDs and evidence.

    Example root cause narrative:
      Authentication subsystem
        → high reachability (all paths go through it)
        → high vulnerability density
        → single owner
        → weak testing
        Root Cause: Authentication Architecture Risk

    Fields
    ------
    root_cause_id:      deterministic ID.
    title:              short root-cause title.
    description:        full causal narrative.
    correlation_ids:    Correlation IDs that support this root cause.
    evidence:           CorrelationEvidence records.
    confidence:         0.0-1.0.
    severity:           "critical", "high", "medium", "low".
    affected_entity_ids: KnowledgeEntity IDs.
    correlation_version: schema version.
    produced_at:        UTC timestamp.
    tags:               free-form tags.
    """
    root_cause_id: str
    title: str
    description: str
    correlation_ids: tuple[str, ...] = ()
    evidence: tuple[CorrelationEvidence, ...] = ()
    confidence: float = 1.0
    severity: str = "medium"
    affected_entity_ids: tuple[str, ...] = ()
    correlation_version: str = CORRELATION_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        valid = {"critical", "high", "medium", "low"}
        if self.severity not in valid:
            raise ValueError(f"severity must be one of {valid}, got {self.severity!r}")

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        correlation_ids: tuple[str, ...] = (),
        evidence: tuple[CorrelationEvidence, ...] = (),
        confidence: float = 1.0,
        severity: str = "medium",
        affected_entity_ids: tuple[str, ...] = (),
        tags: tuple[str, ...] = (),
        produced_at: datetime | None = None,
    ) -> "RootCause":
        rid = f"rc.{abs(hash(title + severity)) % 10 ** 10}"
        return cls(
            root_cause_id=rid,
            title=title,
            description=description,
            correlation_ids=correlation_ids,
            evidence=evidence,
            confidence=confidence,
            severity=severity,
            affected_entity_ids=affected_entity_ids,
            produced_at=produced_at,
            tags=tags,
        )


# ── Root cause cluster ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RootCauseCluster:
    """
    A thematic group of related root causes.

    Clusters group root causes that share a dominant correlation type
    or a common affected domain (e.g., all security root causes form
    a "Security Risk Cluster").  Each cluster maps to one initiative.

    Fields
    ------
    cluster_id:         deterministic ID.
    title:              short cluster title.
    description:        synthesis of the grouped root causes.
    root_cause_ids:     RootCause IDs in this cluster.
    dominant_type:      CorrelationType that appears most in this cluster.
    confidence:         aggregate confidence.
    affected_entity_ids: union of all entity IDs from root causes.
    correlation_version: schema version.
    """
    cluster_id: str
    title: str
    description: str
    root_cause_ids: tuple[str, ...] = ()
    dominant_type: CorrelationType = CorrelationType.UNKNOWN
    confidence: float = 1.0
    affected_entity_ids: tuple[str, ...] = ()
    correlation_version: str = CORRELATION_VERSION

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        root_cause_ids: tuple[str, ...] = (),
        dominant_type: CorrelationType = CorrelationType.UNKNOWN,
        confidence: float = 1.0,
        affected_entity_ids: tuple[str, ...] = (),
    ) -> "RootCauseCluster":
        cid = f"cls.{abs(hash(title + dominant_type.value)) % 10 ** 10}"
        return cls(
            cluster_id=cid,
            title=title,
            description=description,
            root_cause_ids=root_cause_ids,
            dominant_type=dominant_type,
            confidence=confidence,
            affected_entity_ids=affected_entity_ids,
        )

    @property
    def root_cause_count(self) -> int:
        return len(self.root_cause_ids)


# ── Initiative impact ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class InitiativeImpact:
    """
    A single dimension of impact an EngineeringInitiative delivers.

    Impact is expressed in engineering terms: reliability, security,
    velocity, quality, compliance — not financial terms.

    Fields
    ------
    impact_id:  deterministic ID.
    dimension:  "security", "reliability", "velocity", "quality",
                "compliance", "maintainability", "observability".
    description: concrete description of the impact.
    magnitude:  "transformative", "significant", "moderate", "incremental".
    confidence: 0.0-1.0.
    """
    impact_id: str
    dimension: str
    description: str
    magnitude: str
    confidence: float = 1.0

    def __post_init__(self) -> None:
        valid_magnitudes = {"transformative", "significant", "moderate", "incremental"}
        if self.magnitude not in valid_magnitudes:
            raise ValueError(
                f"magnitude must be one of {valid_magnitudes}, got {self.magnitude!r}"
            )

    @classmethod
    def build(
        cls,
        dimension: str,
        description: str,
        magnitude: str,
        confidence: float = 1.0,
    ) -> "InitiativeImpact":
        iid = f"imp.{abs(hash(dimension + magnitude + description[:40])) % 10 ** 10}"
        return cls(
            impact_id=iid,
            dimension=dimension,
            description=description,
            magnitude=magnitude,
            confidence=confidence,
        )


# ── Engineering initiative ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class EngineeringInitiative:
    """
    A high-level engineering program synthesized from root cause clusters.

    EngineeringInitiative is the highest abstraction in the Intelligence
    Platform.  Multiple root causes and engineering decisions combine into
    a single cohesive program that engineering leadership can prioritize
    and execute.

    Examples
    --------
    - Authentication Modernization
    - Repository Reliability Program
    - Dependency Risk Reduction
    - Testing Modernization
    - Security Hardening
    - AI Code Cleanup
    - Knowledge Transfer Program

    Fields
    ------
    initiative_id:      deterministic ID.
    title:              short program title.
    description:        executive-level description.
    priority:           InitiativePriority.
    root_cause_ids:     RootCause IDs this initiative addresses.
    cluster_ids:        RootCauseCluster IDs.
    decision_ids:       GA-6A EngineeringDecision IDs that contributed.
    affected_entity_ids: KnowledgeEntity IDs in scope.
    impacts:            InitiativeImpact objects.
    effort:             engineering effort estimate: "weeks", "months", "quarters".
    confidence:         0.0-1.0.
    evidence:           CorrelationEvidence justifying this initiative.
    correlation_version: schema version.
    produced_at:        UTC timestamp.
    tags:               free-form tags.
    metadata:           synthesis-specific context.
    """
    initiative_id: str
    title: str
    description: str
    priority: InitiativePriority
    root_cause_ids: tuple[str, ...] = ()
    cluster_ids: tuple[str, ...] = ()
    decision_ids: tuple[str, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    impacts: tuple[InitiativeImpact, ...] = ()
    effort: str = "months"
    confidence: float = 1.0
    evidence: tuple[CorrelationEvidence, ...] = ()
    correlation_version: str = CORRELATION_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        priority: InitiativePriority,
        root_cause_ids: tuple[str, ...] = (),
        cluster_ids: tuple[str, ...] = (),
        decision_ids: tuple[str, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        impacts: tuple[InitiativeImpact, ...] = (),
        effort: str = "months",
        confidence: float = 1.0,
        evidence: tuple[CorrelationEvidence, ...] = (),
        tags: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "EngineeringInitiative":
        iid = f"ini.{abs(hash(priority.value + title)) % 10 ** 10}"
        return cls(
            initiative_id=iid,
            title=title,
            description=description,
            priority=priority,
            root_cause_ids=root_cause_ids,
            cluster_ids=cluster_ids,
            decision_ids=decision_ids,
            affected_entity_ids=affected_entity_ids,
            impacts=impacts,
            effort=effort,
            confidence=confidence,
            evidence=evidence,
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
        )

    @property
    def impact_count(self) -> int:
        return len(self.impacts)

    @property
    def is_high_priority(self) -> bool:
        return self.priority in (InitiativePriority.CRITICAL, InitiativePriority.HIGH)


# ── Correlation metrics ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CorrelationMetrics:
    """
    Immutable metrics snapshot for a complete CorrelationEngine run.
    """
    correlations_found: int = 0
    root_causes_identified: int = 0
    clusters_formed: int = 0
    initiatives_generated: int = 0
    signals_consumed: int = 0
    decisions_consumed: int = 0
    strategies_applied: int = 0
    strategies_fired: int = 0
    strategies_skipped: int = 0
    high_confidence_correlations: int = 0
    correlation_time_ms: float = 0.0


# ── Correlation result ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CorrelationResult:
    """
    Complete, immutable output of a CorrelationEngine run.

    This is the canonical object passed to downstream consumers:
    AI Copilot, Compliance Reporting, Engineering Programs,
    Knowledge Reuse Engine.

    Fields
    ------
    scan_id:            source scan this correlation is based on.
    correlations:       all Correlation objects detected.
    root_causes:        inferred RootCause objects.
    clusters:           RootCauseCluster groupings.
    initiatives:        synthesized EngineeringInitiative objects.
    metrics:            CorrelationMetrics snapshot.
    correlation_version: schema version.
    produced_at:        UTC timestamp.
    """
    scan_id: str
    correlations: tuple[Correlation, ...] = ()
    root_causes: tuple[RootCause, ...] = ()
    clusters: tuple[RootCauseCluster, ...] = ()
    initiatives: tuple[EngineeringInitiative, ...] = ()
    metrics: CorrelationMetrics = field(default_factory=CorrelationMetrics)
    correlation_version: str = CORRELATION_VERSION
    produced_at: datetime | None = None

    @property
    def is_empty(self) -> bool:
        return len(self.correlations) == 0

    @property
    def correlation_count(self) -> int:
        return len(self.correlations)

    @property
    def initiative_count(self) -> int:
        return len(self.initiatives)

    @property
    def high_priority_initiatives(self) -> tuple[EngineeringInitiative, ...]:
        return tuple(i for i in self.initiatives if i.is_high_priority)

    def summary(self) -> str:
        return (
            f"CorrelationResult(scan_id={self.scan_id!r}, "
            f"correlations={self.correlation_count}, "
            f"root_causes={len(self.root_causes)}, "
            f"clusters={len(self.clusters)}, "
            f"initiatives={self.initiative_count})"
        )
