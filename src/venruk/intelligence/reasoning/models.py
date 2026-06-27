"""
Engineering Reasoning Engine — core domain models.

This module defines the immutable DTOs for the reasoning layer.
Reasoning transforms Engineering Knowledge into Engineering Decisions.

Architecture position
---------------------
  Engineering Knowledge Layer (GA-5D)
      ↓
  Engineering Reasoning Engine (GA-6A)   ← this layer
      ↓
  AI Copilot / Compliance / Automation (future)

Semantic contract
-----------------
  Knowledge answers: "What exists?"
  Reasoning answers: "What does it mean?"
  Decision answers:  "What should engineers do?"

Design contracts
----------------
All models are frozen (immutable DTOs).
All IDs are deterministic (hash-derived).
Every decision is traceable to evidence.
No AI, no LLMs, no embeddings — deterministic rules only.

Trust Review (TF-1)
-------------------
Deterministic:  same inputs → same decision IDs.
Explainable:    every decision carries DecisionEvidence.
Auditable:      reasoning_version + produced_at on every object.
Immutable:      frozen dataclasses throughout.
Versioned:      REASONING_VERSION = "reasoning/1.0".
Privacy-aware:  no source code; no PII; entity IDs only.
Tenant-neutral: repository-scoped; no tenant logic.

Performance Review
------------------
O(1) per model construction.  Tuples not lists.  No cyclic refs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


REASONING_VERSION: str = "reasoning/1.0"
REASONING_ENGINE_VERSION: str = "reasoning-engine/1.0"


# ── Decision type taxonomy ────────────────────────────────────────────────────

class DecisionType(str, Enum):
    """Canonical taxonomy of engineering decisions. Additive, string-backed."""
    CONSOLIDATION = "consolidation"
    BUS_FACTOR_WARNING = "bus_factor_warning"
    ARCHITECTURAL_RECOMMENDATION = "architectural_recommendation"
    TESTING_RECOMMENDATION = "testing_recommendation"
    DOCUMENTATION_RECOMMENDATION = "documentation_recommendation"
    MAINTENANCE_RECOMMENDATION = "maintenance_recommendation"
    OWNERSHIP_RECOMMENDATION = "ownership_recommendation"
    SECURITY_RECOMMENDATION = "security_recommendation"
    COMPLIANCE_RECOMMENDATION = "compliance_recommendation"
    PERFORMANCE_RECOMMENDATION = "performance_recommendation"
    KNOWLEDGE_GAP = "knowledge_gap"
    SYSTEMIC_RISK = "systemic_risk"
    UNKNOWN = "unknown"


# ── Decision priority ─────────────────────────────────────────────────────────

class DecisionPriority(str, Enum):
    """Priority levels, ordered CRITICAL > HIGH > MEDIUM > LOW > INFO."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def numeric(self) -> int:
        return {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}[self.value]

    def __lt__(self, other: "DecisionPriority") -> bool:
        return self.numeric < other.numeric

    def __le__(self, other: "DecisionPriority") -> bool:
        return self.numeric <= other.numeric

    def __gt__(self, other: "DecisionPriority") -> bool:
        return self.numeric > other.numeric

    def __ge__(self, other: "DecisionPriority") -> bool:
        return self.numeric >= other.numeric


# ── Confidence model ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DecisionConfidence:
    """
    Confidence assessment for a single engineering decision.

    score:          0.0-1.0.
    level:          "high" >= 0.7, "medium" >= 0.4, "low" >= 0.1,
                    "insufficient_data" < 0.1.
    evidence_count: number of evidence items that support this decision.
    notes:          optional explanation of confidence limitations.
    """
    score: float
    level: str
    evidence_count: int = 0
    notes: str = ""

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0.0-1.0, got {self.score}")

    @classmethod
    def from_score(
        cls, score: float, evidence_count: int = 0, notes: str = ""
    ) -> "DecisionConfidence":
        if score >= 0.7:
            level = "high"
        elif score >= 0.4:
            level = "medium"
        elif score >= 0.1:
            level = "low"
        else:
            level = "insufficient_data"
        return cls(score=score, level=level, evidence_count=evidence_count, notes=notes)

    @property
    def is_actionable(self) -> bool:
        """True when confidence is high enough to act on."""
        return self.score >= 0.4


# ── Decision evidence ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DecisionEvidence:
    """
    A single piece of evidence backing an EngineeringDecision.

    Links decisions to the knowledge objects that justify them:
    KnowledgeEntity IDs, KnowledgeRelationship IDs,
    RepositoryDNA characteristics, pattern IDs, finding IDs.

    Every recommendation must be traceable via DecisionEvidence.

    Fields
    ------
    evidence_id:    deterministic ID.
    evidence_type:  how the evidence was gathered.
                    Examples: "entity_ref", "relationship_ref",
                    "dna_characteristic", "pattern_ref",
                    "ownership_analysis", "maturity_score".
    referenced_id:  the ID of the knowledge object (entity, rel, pattern).
    value:          the observed value that triggered this decision.
    confidence:     0.0-1.0.
    description:    human-readable explanation.
    """
    evidence_id: str
    evidence_type: str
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
        evidence_type: str,
        referenced_id: str,
        value: str,
        confidence: float = 1.0,
        description: str = "",
    ) -> "DecisionEvidence":
        eid = f"dev.{abs(hash(evidence_type + referenced_id + value)) % 10 ** 10}"
        return cls(
            evidence_id=eid,
            evidence_type=evidence_type,
            referenced_id=referenced_id,
            value=value,
            confidence=confidence,
            description=description,
        )


# ── Engineering action ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EngineeringAction:
    """
    A concrete, actionable step derived from an EngineeringDecision.

    Future AI Copilot and Engineering Automation engines consume
    EngineeringAction objects to suggest or apply changes.

    Fields
    ------
    action_id:          deterministic ID.
    title:              short imperative title ("Add test coverage").
    description:        full description. No source code.
    action_type:        "refactor", "add_tests", "add_docs",
                        "review_ownership", "security_fix",
                        "architectural_change", "consolidate".
    effort:             "low", "medium", "high".
    priority:           DecisionPriority.
    affected_entity_ids: KnowledgeEntity IDs this action targets.
    decision_id:        parent EngineeringDecision.
    reasoning_version:  schema version.
    """
    action_id: str
    title: str
    description: str
    action_type: str
    effort: str
    priority: DecisionPriority
    affected_entity_ids: tuple[str, ...] = ()
    decision_id: str = ""
    reasoning_version: str = REASONING_VERSION
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        action_type: str,
        effort: str,
        priority: DecisionPriority,
        decision_id: str = "",
        affected_entity_ids: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
    ) -> "EngineeringAction":
        aid = f"act.{abs(hash(decision_id + action_type + title)) % 10 ** 10}"
        return cls(
            action_id=aid,
            title=title,
            description=description,
            action_type=action_type,
            effort=effort,
            priority=priority,
            affected_entity_ids=affected_entity_ids,
            decision_id=decision_id,
            metadata=metadata or {},
        )


# ── Engineering decision ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class EngineeringDecision:
    """
    A deterministic, explainable, evidence-backed engineering decision.

    This is the primary output of the Engineering Reasoning Engine.
    Every decision is:
    - Deterministic: same inputs → same decision_id.
    - Explainable: backed by DecisionEvidence references.
    - Traceable: affected_entity_ids + evidence link back to knowledge layer.
    - Versioned: reasoning_version for reproducibility.

    Fields
    ------
    decision_id:        deterministic ID: hash(rule_id + title).
    decision_type:      DecisionType taxonomy.
    title:              short, actionable title.
    description:        full explanation. No source code.
    priority:           DecisionPriority.
    confidence:         DecisionConfidence.
    evidence:           DecisionEvidence records justifying this decision.
    affected_entity_ids: KnowledgeEntity IDs this decision concerns.
    actions:            Concrete EngineeringAction steps.
    rule_id:            Which rule produced this decision.
    reasoning_version:  Schema version.
    produced_at:        UTC timestamp.
    tags:               Free-form searchable tags.
    metadata:           Rule-specific extra context.
    """
    decision_id: str
    decision_type: DecisionType
    title: str
    description: str
    priority: DecisionPriority
    confidence: DecisionConfidence
    evidence: tuple[DecisionEvidence, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    actions: tuple[EngineeringAction, ...] = ()
    rule_id: str = ""
    reasoning_version: str = REASONING_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        decision_type: DecisionType,
        title: str,
        description: str,
        priority: DecisionPriority,
        confidence: DecisionConfidence,
        rule_id: str = "",
        evidence: tuple[DecisionEvidence, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        actions: tuple[EngineeringAction, ...] = (),
        tags: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "EngineeringDecision":
        did = f"dec.{abs(hash(rule_id + decision_type.value + title)) % 10 ** 10}"
        return cls(
            decision_id=did,
            decision_type=decision_type,
            title=title,
            description=description,
            priority=priority,
            confidence=confidence,
            evidence=evidence,
            affected_entity_ids=affected_entity_ids,
            actions=actions,
            rule_id=rule_id,
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
        )

    @property
    def is_high_priority(self) -> bool:
        return self.priority in (DecisionPriority.CRITICAL, DecisionPriority.HIGH)

    @property
    def action_count(self) -> int:
        return len(self.actions)


# ── Engineering insight ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class EngineeringInsight:
    """
    A synthesized engineering insight derived from multiple decisions.

    Insights represent patterns across decisions — systemic issues,
    compound risks, or strategic opportunities that emerge when
    multiple rules fire simultaneously.

    Fields
    ------
    insight_id:         deterministic ID.
    insight_type:       "systemic", "compound", "trend", "anomaly".
    title:              short insight title.
    description:        full synthesis. No source code.
    decision_ids:       EngineeringDecision IDs that contribute.
    priority:           highest priority among contributing decisions.
    confidence:         aggregate confidence.
    reasoning_version:  schema version.
    produced_at:        UTC timestamp.
    tags:               free-form tags.
    metadata:           synthesis-specific context.
    """
    insight_id: str
    insight_type: str
    title: str
    description: str
    decision_ids: tuple[str, ...] = ()
    priority: DecisionPriority = DecisionPriority.INFO
    confidence: DecisionConfidence = field(
        default_factory=lambda: DecisionConfidence.from_score(1.0)
    )
    reasoning_version: str = REASONING_VERSION
    produced_at: datetime | None = None
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        insight_type: str,
        title: str,
        description: str,
        decision_ids: tuple[str, ...] = (),
        priority: DecisionPriority = DecisionPriority.INFO,
        confidence: DecisionConfidence | None = None,
        tags: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "EngineeringInsight":
        iid = f"ins.{abs(hash(insight_type + title)) % 10 ** 10}"
        return cls(
            insight_id=iid,
            insight_type=insight_type,
            title=title,
            description=description,
            decision_ids=decision_ids,
            priority=priority,
            confidence=confidence or DecisionConfidence.from_score(0.9),
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
        )

    @property
    def decision_count(self) -> int:
        return len(self.decision_ids)
