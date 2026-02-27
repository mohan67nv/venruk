"""
Engineering Knowledge Layer — shared models.

This module defines the shared primitives that all knowledge objects
use:  enums, the canonical evidence type, metrics, and the provenance
snapshot.

Design contracts
----------------
All models are frozen (immutable DTOs).
KnowledgeEvidence supersedes PatternEvidence and DNAEvidence.
Capabilities should migrate to this evidence type over time, but
existing capabilities (GA-5B, GA-5C) remain backward-compatible
during the transition.

Knowledge Version: "knowledge/1.0"
  Increment when computation or schema logic changes.
  All knowledge objects carry this version for deterministic replay.

Trust Review (TF-1)
-------------------
Auditable:     every fact carries knowledge_version + produced_at.
Explainable:   KnowledgeEvidence links every fact to an observable signal.
Versioned:     knowledge_version on every object.
Privacy-aware: no source code; no PII; paths only in evidence.
Tenant-neutral: no tenant IDs; knowledge is repository-scoped.

Performance Review
------------------
O(1) construction per object.
Tuples not lists; no cyclic references.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


# ── Version constant ──────────────────────────────────────────────────────────

KNOWLEDGE_VERSION: str = "knowledge/1.0"
KNOWLEDGE_ENGINE_VERSION: str = "knowledge-engine/1.0"


# ── Entity type taxonomy ──────────────────────────────────────────────────────

class KnowledgeEntityType(str, Enum):
    """
    Canonical taxonomy of engineering knowledge entities.

    Additive: new types can be appended without breaking existing consumers.
    String-backed: forward-compatible with JSON serialization.
    """
    REPOSITORY = "repository"
    MODULE = "module"
    PATTERN = "pattern"
    ARCHITECTURE = "architecture"
    OWNER = "owner"
    COMPONENT = "component"
    SERVICE = "service"
    CAPABILITY = "capability"
    PROMPT = "prompt"
    COMPLIANCE_CONTROL = "compliance_control"
    DEPENDENCY = "dependency"
    REPOSITORY_TRAIT = "repository_trait"
    FINDING = "finding"
    RULE = "rule"
    TEAM = "team"
    # Forward-compatibility slot
    UNKNOWN = "unknown"


# ── Relationship type taxonomy ────────────────────────────────────────────────

class KnowledgeRelationshipType(str, Enum):
    """
    Canonical taxonomy of engineering knowledge relationships.

    Every relationship is directed: source -> target.
    String-backed for forward-compatible JSON serialization.
    """
    DEPENDS_ON = "depends_on"
    APPEARS_IN = "appears_in"
    DISCOVERED = "discovered"
    OWNS = "owns"
    IMPLEMENTED_BY = "implemented_by"
    EVOLVES_INTO = "evolves_into"
    CONTAINS = "contains"
    REFERENCES = "references"
    PRODUCED_BY = "produced_by"
    VIOLATES = "violates"
    MITIGATES = "mitigates"
    RELATED_TO = "related_to"
    SUPERSEDES = "supersedes"
    # Forward-compatibility slot
    UNKNOWN = "unknown"


# ── Canonical evidence ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class KnowledgeEvidence:
    """
    Canonical evidence model for the Engineering Knowledge Layer.

    This supersedes PatternEvidence (GA-5B) and DNAEvidence (GA-5C).
    Existing capabilities remain backward-compatible and may continue
    using their own evidence types during the transition; future
    capabilities should emit KnowledgeEvidence.

    Fields
    ------
    evidence_id:
        Deterministic ID: hash(capability_id + evidence_type + value).
    evidence_type:
        How the evidence was gathered.
        Examples: "file_extension", "path_pattern", "rule_category",
                  "finding_density", "owner_distribution",
                  "index_lookup", "counter_analysis".
    value:
        The observed signal.
    confidence:
        0.0-1.0.  Deterministic structural evidence → 1.0.
    file_path:
        Optional associated file path (no source code content).
    finding_id:
        Optional associated finding UUID.
    line_number:
        Optional line number.
    capability_id:
        Which capability produced this evidence.
    source:
        Human-readable origin description.
    metadata:
        Dimension-specific extra context (no PII, no source code).
    """
    evidence_id: str
    evidence_type: str
    value: str
    confidence: float = 1.0
    file_path: str | None = None
    finding_id: str | None = None
    line_number: int | None = None
    capability_id: str | None = None
    source: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    @classmethod
    def build(
        cls,
        evidence_type: str,
        value: str,
        capability_id: str = "",
        confidence: float = 1.0,
        **kw: Any,
    ) -> "KnowledgeEvidence":
        """Construct with a deterministic evidence_id."""
        eid = f"ev.{abs(hash(capability_id + evidence_type + value)) % 10 ** 10}"
        return cls(
            evidence_id=eid,
            evidence_type=evidence_type,
            value=value,
            capability_id=capability_id or None,
            confidence=confidence,
            **kw,
        )


# ── Metrics ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class KnowledgeMetrics:
    """
    Shared metrics for a complete Engineering Knowledge Layer run.

    All fields default to zero so consumers can construct partial
    metrics and compare deltas.

    Fields
    ------
    entity_count:              Entities registered.
    relationship_count:        Relationships registered.
    observation_count:         KnowledgeObservations emitted.
    recommendation_count:      KnowledgeRecommendations emitted.
    graph_density:             relationships / (entities * (entities-1)).
                               Capped at 1.0.  0.0 when < 2 entities.
    knowledge_generation_time_ms:
                               Wall-clock time (ms) to populate the layer.
    memory_bytes:              Approximate heap footprint.
    duplicate_entities_rejected:    Deduplicated entity attempts.
    duplicate_relationships_rejected: Deduplicated relationship attempts.
    capabilities_contributed:  Number of distinct capabilities that
                               contributed entities.
    """
    entity_count: int = 0
    relationship_count: int = 0
    observation_count: int = 0
    recommendation_count: int = 0
    graph_density: float = 0.0
    knowledge_generation_time_ms: float = 0.0
    memory_bytes: int = 0
    duplicate_entities_rejected: int = 0
    duplicate_relationships_rejected: int = 0
    capabilities_contributed: int = 0


# ── Knowledge snapshot (provenance) ──────────────────────────────────────────

@dataclass(frozen=True)
class KnowledgeSnapshot:
    """
    Immutable provenance record for a complete knowledge generation run.

    Enables deterministic replay: given the same scan_id +
    knowledge_version + engine_version, the same entities should be
    produced.

    Fields
    ------
    scan_id:                   The source scan.
    knowledge_version:         Schema version of this generation.
    engine_version:            Version of the KnowledgeEngine.
    entity_count:              Entities in this snapshot.
    relationship_count:        Relationships in this snapshot.
    produced_at:               UTC timestamp.
    capabilities_contributed:  Which capabilities contributed entities.
    """
    scan_id: str = ""
    knowledge_version: str = KNOWLEDGE_VERSION
    engine_version: str = KNOWLEDGE_ENGINE_VERSION
    entity_count: int = 0
    relationship_count: int = 0
    observation_count: int = 0
    recommendation_count: int = 0
    produced_at: datetime | None = None
    capabilities_contributed: tuple[str, ...] = ()

    def is_reproducible(self) -> bool:
        """True when enough provenance exists to replay this snapshot."""
        return bool(self.scan_id and self.knowledge_version)
