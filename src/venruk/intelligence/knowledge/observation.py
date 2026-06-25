"""
Canonical observation and recommendation contracts for the
Engineering Knowledge Layer.

KnowledgeObservation
    Canonical observation emitted by any capability.
    Replaces RepositoryObservation for knowledge-layer consumers.
    Pattern Engine and DNA Engine can both emit these.

KnowledgeRecommendation
    Canonical recommendation consumed by AI Copilot and future engines.
    Replaces RepositoryRecommendation for knowledge-layer consumers.

Design contracts
----------------
Frozen dataclasses.
entity_ids links observations to concrete KnowledgeEntity objects,
providing a navigation path from observation back to evidence.

Trust Review: no source code; no PII; auditable via knowledge_version.
Performance: O(1) construction.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEvidence,
)


@dataclass(frozen=True)
class KnowledgeObservation:
    """
    Canonical observation contract for the Engineering Knowledge Layer.

    Any intelligence capability may emit KnowledgeObservation objects.
    Future consumers (AI Copilot, Compliance Engine, Evolution Engine)
    should consume these directly.

    Fields
    ------
    observation_id:
        Deterministic ID.
    kind:
        Observation category.
        Examples: "pattern", "knowledge", "risk", "maturity",
                  "ownership", "architecture", "dna".
    title:
        Short, human-readable title.
    description:
        Full human-readable description.  No source code.
    entity_ids:
        KnowledgeEntity IDs associated with this observation.
        Enables navigation from observation to evidence.
    confidence:
        0.0-1.0.
    severity:
        "critical", "high", "medium", "low", "info".
    evidence:
        KnowledgeEvidence records supporting this observation.
    created_by:
        capability_id that produced this observation.
    produced_at:
        UTC timestamp.
    knowledge_version:
        Schema version.
    tags:
        Free-form searchable tags.
    metadata:
        Capability-specific context (no source code, no PII).
    """
    observation_id: str
    kind: str
    title: str
    description: str
    entity_ids: tuple[str, ...] = ()
    confidence: float = 1.0
    severity: str = "info"
    evidence: tuple[KnowledgeEvidence, ...] = ()
    created_by: str = ""
    produced_at: datetime | None = None
    knowledge_version: str = KNOWLEDGE_VERSION
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        valid_severities = ("critical", "high", "medium", "low", "info")
        if self.severity not in valid_severities:
            raise ValueError(
                f"severity must be one of {valid_severities}, got {self.severity!r}"
            )

    @classmethod
    def build(
        cls,
        kind: str,
        title: str,
        description: str,
        capability_id: str = "",
        confidence: float = 1.0,
        severity: str = "info",
        entity_ids: tuple[str, ...] = (),
        evidence: tuple[KnowledgeEvidence, ...] = (),
        tags: tuple[str, ...] = (),
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "KnowledgeObservation":
        oid = f"obs.{abs(hash(capability_id + kind + title)) % 10 ** 10}"
        return cls(
            observation_id=oid,
            kind=kind,
            title=title,
            description=description,
            entity_ids=entity_ids,
            confidence=confidence,
            severity=severity,
            evidence=evidence,
            created_by=capability_id,
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
        )


@dataclass(frozen=True)
class KnowledgeRecommendation:
    """
    Canonical recommendation contract for the Engineering Knowledge Layer.

    Future AI Copilot and Compliance Intelligence engines should consume
    KnowledgeRecommendation objects directly rather than
    RepositoryRecommendation.

    Fields
    ------
    recommendation_id:
        Deterministic ID.
    title:
        Short, actionable recommendation title.
    description:
        Full recommendation text.  No source code content.
    priority:
        "critical", "high", "medium", "low".
    entity_ids:
        KnowledgeEntity IDs to which this recommendation applies.
    confidence:
        0.0-1.0.
    evidence:
        KnowledgeEvidence supporting this recommendation.
    created_by:
        capability_id that produced this recommendation.
    produced_at:
        UTC timestamp.
    knowledge_version:
        Schema version.
    tags:
        Free-form searchable tags.
    metadata:
        Capability-specific context.
    effort:
        Estimated remediation effort: "low", "medium", "high".
    category:
        High-level category: "security", "quality", "architecture",
        "testing", "compliance", "ownership", "documentation".
    """
    recommendation_id: str
    title: str
    description: str
    priority: str = "medium"
    entity_ids: tuple[str, ...] = ()
    confidence: float = 1.0
    evidence: tuple[KnowledgeEvidence, ...] = ()
    created_by: str = ""
    produced_at: datetime | None = None
    knowledge_version: str = KNOWLEDGE_VERSION
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)
    effort: str = "medium"
    category: str = "quality"

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        valid_priorities = ("critical", "high", "medium", "low")
        if self.priority not in valid_priorities:
            raise ValueError(
                f"priority must be one of {valid_priorities}, got {self.priority!r}"
            )

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        capability_id: str = "",
        priority: str = "medium",
        confidence: float = 1.0,
        entity_ids: tuple[str, ...] = (),
        evidence: tuple[KnowledgeEvidence, ...] = (),
        tags: tuple[str, ...] = (),
        effort: str = "medium",
        category: str = "quality",
        metadata: dict[str, Any] | None = None,
        produced_at: datetime | None = None,
    ) -> "KnowledgeRecommendation":
        rid = f"rec.{abs(hash(capability_id + title)) % 10 ** 10}"
        return cls(
            recommendation_id=rid,
            title=title,
            description=description,
            priority=priority,
            entity_ids=entity_ids,
            confidence=confidence,
            evidence=evidence,
            created_by=capability_id,
            produced_at=produced_at,
            tags=tags,
            metadata=metadata or {},
            effort=effort,
            category=category,
        )
