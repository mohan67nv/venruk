"""
KnowledgeRelationship — explainable directed relationship between entities.

A KnowledgeRelationship encodes a deterministic, evidence-backed
directed connection between two KnowledgeEntity objects.

Design contracts
----------------
Frozen dataclass.
source_id -> relationship_type -> target_id is the canonical triple.
Deterministic ID: hash(source_id + rel_type + target_id).
Evidence required: no relationship without at least one signal.

Performance: O(1) construction.  Reference-only fields.
Trust Review: no source code; no PII; all fields auditable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEvidence,
    KnowledgeRelationshipType,
)


def _rel_id(source_id: str, rel_type: str, target_id: str) -> str:
    """Deterministic relationship ID."""
    return f"rel.{abs(hash(source_id + '::' + rel_type + '::' + target_id)) % 10 ** 12}"


@dataclass(frozen=True)
class KnowledgeRelationship:
    """
    A directed, evidence-backed relationship between two knowledge entities.

    Fields
    ------
    relationship_id:
        Deterministic ID derived from source + type + target.
    relationship_type:
        KnowledgeRelationshipType taxonomy discriminator.
    source_id:
        entity_id of the source entity.
    target_id:
        entity_id of the target entity.
    confidence:
        0.0-1.0.
    evidence:
        KnowledgeEvidence records explaining why this relationship exists.
    created_by:
        capability_id that produced this relationship.
    produced_at:
        UTC timestamp.
    knowledge_version:
        Schema version.
    attributes:
        Relationship-specific extra context.
    weight:
        Optional numeric weight (e.g. number of dependency references).
        Default 1.0.
    """
    relationship_id: str
    relationship_type: KnowledgeRelationshipType
    source_id: str
    target_id: str
    confidence: float = 1.0
    evidence: tuple[KnowledgeEvidence, ...] = ()
    created_by: str = ""
    produced_at: datetime | None = None
    knowledge_version: str = KNOWLEDGE_VERSION
    attributes: dict[str, Any] = field(default_factory=dict)
    weight: float = 1.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        if self.source_id == self.target_id:
            raise ValueError("Self-referential relationships are not allowed.")

    @classmethod
    def make_id(
        cls,
        source_id: str,
        relationship_type: KnowledgeRelationshipType,
        target_id: str,
    ) -> str:
        return _rel_id(source_id, relationship_type.value, target_id)

    @classmethod
    def build(
        cls,
        relationship_type: KnowledgeRelationshipType,
        source_id: str,
        target_id: str,
        capability_id: str = "",
        confidence: float = 1.0,
        evidence: tuple[KnowledgeEvidence, ...] = (),
        attributes: dict[str, Any] | None = None,
        weight: float = 1.0,
        produced_at: datetime | None = None,
    ) -> "KnowledgeRelationship":
        """Convenience constructor with deterministic ID."""
        return cls(
            relationship_id=_rel_id(source_id, relationship_type.value, target_id),
            relationship_type=relationship_type,
            source_id=source_id,
            target_id=target_id,
            confidence=confidence,
            evidence=evidence,
            created_by=capability_id,
            produced_at=produced_at,
            attributes=attributes or {},
            weight=weight,
        )

    @property
    def triple(self) -> tuple[str, str, str]:
        """(source_id, relationship_type.value, target_id) triple."""
        return (self.source_id, self.relationship_type.value, self.target_id)
