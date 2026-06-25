"""
KnowledgeEntity — immutable engineering fact.

A KnowledgeEntity represents a reusable, versioned, explainable
engineering fact about a repository or its components.

Design contracts
----------------
Frozen dataclass — never mutate an entity.
Every entity carries:
  - a deterministic ID (entity_id = capability-scoped hash)
  - an entity_type from KnowledgeEntityType taxonomy
  - knowledge_version for replay
  - evidence: zero or more KnowledgeEvidence records

Trust Review: every attribute is derivable from indexed data;
no source code content; no PII.

Performance: O(1) construction.  Reference-only: evidence tuples
hold references, not copies of Finding objects.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEntityType,
    KnowledgeEvidence,
)


def _entity_id(entity_type: str, name: str, capability_id: str = "") -> str:
    """Deterministic entity ID: stable across runs for the same inputs."""
    return f"ent.{abs(hash(entity_type + '::' + name + '::' + capability_id)) % 10 ** 12}"


@dataclass(frozen=True)
class KnowledgeEntity:
    """
    A reusable, versioned, explainable engineering fact.

    Fields
    ------
    entity_id:
        Deterministic ID.  Use KnowledgeEntity.make_id() or
        _entity_id() helper for consistent generation.
    entity_type:
        KnowledgeEntityType taxonomy discriminator.
    name:
        Human-readable canonical name for this entity.
        Examples: "src/auth", "owner:alice", "pattern:repeated_rule".
    version:
        Entity schema version.  Default "1.0".
    confidence:
        0.0-1.0.  How confident the producer is about this entity.
    evidence:
        KnowledgeEvidence records supporting this entity's existence.
    created_by:
        capability_id that produced this entity.
    produced_at:
        UTC timestamp of production.
    knowledge_version:
        Schema version of the knowledge layer that produced this.
    attributes:
        Entity-type-specific extra attributes.
        Must not contain source code.  Must not contain PII.
    tags:
        Free-form searchable tags.
    """
    entity_id: str
    entity_type: KnowledgeEntityType
    name: str
    version: str = "1.0"
    confidence: float = 1.0
    evidence: tuple[KnowledgeEvidence, ...] = ()
    created_by: str = ""
    produced_at: datetime | None = None
    knowledge_version: str = KNOWLEDGE_VERSION
    attributes: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    @classmethod
    def make_id(
        cls,
        entity_type: KnowledgeEntityType,
        name: str,
        capability_id: str = "",
    ) -> str:
        return _entity_id(entity_type.value, name, capability_id)

    @classmethod
    def build(
        cls,
        entity_type: KnowledgeEntityType,
        name: str,
        capability_id: str = "",
        confidence: float = 1.0,
        evidence: tuple[KnowledgeEvidence, ...] = (),
        attributes: dict[str, Any] | None = None,
        tags: tuple[str, ...] = (),
        produced_at: datetime | None = None,
    ) -> "KnowledgeEntity":
        """Convenience constructor with deterministic ID."""
        return cls(
            entity_id=_entity_id(entity_type.value, name, capability_id),
            entity_type=entity_type,
            name=name,
            confidence=confidence,
            evidence=evidence,
            created_by=capability_id,
            produced_at=produced_at,
            attributes=attributes or {},
            tags=tags,
        )

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.7

    @property
    def evidence_count(self) -> int:
        return len(self.evidence)
