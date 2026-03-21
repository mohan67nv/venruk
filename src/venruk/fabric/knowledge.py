"""GA-8B — Organization Knowledge Models.

Immutable DTOs for federated organization knowledge. Every object:
  - Inherits PlatformResult or PlatformArtifact (trust chain)
  - Carries KnowledgeSource(s) — provenance to originating repo
  - Uses generate_id() with PlatformScope.ORGANIZATION for globally unique IDs
  - Never duplicates RepositoryMemory data — references only

Architecture principle
----------------------
RepositoryMemory is authoritative.
OrganizationKnowledge is a federated VIEW over multiple RepositoryMemory instances.
Nothing in this module owns intelligence — it federates it.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformResult,
    PlatformArtifact,
    PlatformScope,
    PlatformConfidence,
    PlatformProvenance,
    platform_version_for,
    generate_id,
)


KNOWLEDGE_FEDERATION_VERSION: str = "knowledge-federation/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeSource — provenance: which repo contributed this knowledge
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class KnowledgeSource:
    """Provenance record linking organization knowledge to its repository origin.

    Every OrganizationEntity carries one KnowledgeSource per contributing
    repository. This preserves the trust chain from org-level conclusions
    back to the authoritative RepositoryMemory.

    Fields
    ------
    repo_id:      repository that contributed this knowledge.
    entity_id:    canonical entity ID within that repository (MemoryNode.node_id).
    confidence:   confidence score from the source RepositoryMemory node.
    scan_id:      which scan produced this knowledge.
    last_seen_at: when this entity was last seen in the source repo.
    capability_tags: capability tags from the source entity.
    knowledge_version: knowledge_version from the source MemoryNode.
    """
    repo_id: str
    entity_id: str
    confidence: float = 1.0
    scan_id: str = ""
    last_seen_at: datetime | None = None
    capability_tags: tuple[str, ...] = ()
    knowledge_version: str = ""

    @property
    def is_fresh(self) -> bool:
        """True if knowledge was seen in the last 30 days."""
        if self.last_seen_at is None:
            return False
        from datetime import UTC, timedelta
        return (datetime.now(UTC) - self.last_seen_at).days < 30


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeConflict — deterministic conflict classification
# ══════════════════════════════════════════════════════════════════════════════

class ConflictType(str, Enum):
    """Deterministic classification of knowledge conflicts."""
    SAME_NAME_DIFFERENT_TYPE = "same_name_different_type"
    CONFLICTING_OWNERSHIP = "conflicting_ownership"
    EVOLUTION = "evolution"          # same capability, newer version in one repo
    COMPLEMENTARY = "complementary"  # different but compatible implementations
    DUPLICATE = "duplicate"          # same implementation in multiple repos
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class KnowledgeConflict(PlatformArtifact):
    """Deterministic conflict between knowledge from different repositories.

    A conflict does NOT mean error. It means the federation engine detected
    that two or more repos define knowledge with the same name/type but
    with incompatible characteristics.

    Design: conflicts are classified deterministically, never silently discarded.
    Consumers decide how to handle (ignore, merge, escalate).
    """
    entity_name: str = ""
    entity_type: str = ""
    conflict_type: str = ConflictType.UNKNOWN.value
    sources: tuple[KnowledgeSource, ...] = ()
    description: str = ""
    is_resolvable: bool = True

    @classmethod
    def build(
        cls,
        entity_name: str,
        entity_type: str,
        conflict_type: ConflictType,
        sources: tuple[KnowledgeSource, ...],
        description: str = "",
    ) -> "KnowledgeConflict":
        return cls(
            identity=generate_id(
                "kconflict", entity_type, entity_name, scope=PlatformScope.ORGANIZATION,
            ),
            entity_name=entity_name,
            entity_type=entity_type,
            conflict_type=conflict_type.value,
            sources=sources,
            description=description or f"{len(sources)} repos define conflicting '{entity_name}'",
        )


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationEntity — federated entity with multi-repo provenance
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class OrganizationEntity(PlatformResult):
    """An engineering entity known across multiple repositories.

    Produced by the KnowledgeFederationEngine by merging MemoryNode instances
    from multiple RepositoryMemory instances that refer to the same entity.

    Design
    ------
    - `org_entity_id` is the globally unique ID for this entity (SHA-256,
       org-scope-namespaced).
    - `sources` lists every repository where this entity was found, with
       the original confidence and provenance from each RepositoryMemory.
    - The `aggregate_confidence` is the weighted average of source confidences.
    - RepositoryMemory remains authoritative — this object references it.
    """
    org_entity_id: str = ""
    entity_name: str = ""
    entity_type: str = ""
    sources: tuple[KnowledgeSource, ...] = ()
    aggregate_confidence: float = 0.0
    capability_tags: tuple[str, ...] = ()
    first_seen_scan: str = ""
    first_seen_at: datetime | None = None

    @classmethod
    def build(
        cls,
        entity_name: str,
        entity_type: str,
        sources: tuple[KnowledgeSource, ...],
        capability_tags: tuple[str, ...] = (),
        org_id: str = "",
    ) -> "OrganizationEntity":
        scope_id = f"{org_id}::{entity_type}::{entity_name}"
        oid = generate_id("oid", entity_type, entity_name, scope=scope_id)
        agg_conf = (
            sum(s.confidence for s in sources) / len(sources) if sources else 0.0
        )
        all_tags = tuple(sorted(set(t for s in sources for t in s.capability_tags)))
        vers = platform_version_for("fabric", KNOWLEDGE_FEDERATION_VERSION)
        prov = PlatformProvenance(
            engine_name="knowledge-federation",
            engine_version=KNOWLEDGE_FEDERATION_VERSION,
            consumed_versions={
                s.repo_id: s.knowledge_version for s in sources if s.knowledge_version
            },
        )
        return cls(
            identity=oid,
            org_entity_id=oid,
            entity_name=entity_name,
            entity_type=entity_type,
            sources=sources,
            aggregate_confidence=round(agg_conf, 4),
            capability_tags=all_tags or capability_tags,
            version=vers,
            provenance=prov,
            confidence=PlatformConfidence(
                score=round(agg_conf, 4),
                source="knowledge-federation",
                explanation=f"Aggregated from {len(sources)} repository sources",
            ),
        )

    @property
    def repository_count(self) -> int:
        return len(self.sources)

    @property
    def is_shared(self) -> bool:
        """True if this entity appears in more than one repository."""
        return len(set(s.repo_id for s in self.sources)) > 1

    @property
    def repo_ids(self) -> tuple[str, ...]:
        return tuple(sorted(set(s.repo_id for s in self.sources)))


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeFederationResult — output of a federation query
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class KnowledgeFederationResult(PlatformResult):
    """Output of a KnowledgeFederationEngine federation operation.

    Carries federated entities, detected conflicts, and metadata
    about the federation itself.
    """
    entities: tuple[OrganizationEntity, ...] = ()
    conflicts: tuple[KnowledgeConflict, ...] = ()
    sources_count: int = 0
    entities_found: int = 0
    conflicts_found: int = 0
    organization_id: str = ""
    federated_at: datetime | None = None

    @classmethod
    def build(
        cls,
        entities: tuple[OrganizationEntity, ...],
        conflicts: tuple[KnowledgeConflict, ...],
        sources_count: int,
        organization_id: str = "",
    ) -> "KnowledgeFederationResult":
        import datetime as dt
        vers = platform_version_for("fabric", KNOWLEDGE_FEDERATION_VERSION)
        return cls(
            identity=generate_id(
                "kfed", organization_id, str(len(entities)), scope=PlatformScope.ORGANIZATION,
            ),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="knowledge-federation",
                engine_version=KNOWLEDGE_FEDERATION_VERSION,
            ),
            entities=entities,
            conflicts=conflicts,
            sources_count=sources_count,
            entities_found=len(entities),
            conflicts_found=len(conflicts),
            organization_id=organization_id,
            federated_at=dt.datetime.now(dt.UTC),
        )

    @property
    def shared_entities(self) -> tuple[OrganizationEntity, ...]:
        """Entities that appear in more than one repository."""
        return tuple(e for e in self.entities if e.is_shared)

    @property
    def has_conflicts(self) -> bool:
        return len(self.conflicts) > 0


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationKnowledgeSnapshot — point-in-time org knowledge
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class OrganizationKnowledgeSnapshot(PlatformResult):
    """Point-in-time snapshot of organization knowledge.

    Produced when a full federation pass completes. Captures what the
    organization knew at a given moment across all repositories.
    """
    organization_id: str = ""
    total_entities: int = 0
    shared_entities: int = 0
    unique_repos: int = 0
    total_conflicts: int = 0
    captured_at: datetime | None = None
    repo_ids: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        organization_id: str,
        federation_result: KnowledgeFederationResult,
        repo_ids: tuple[str, ...] = (),
    ) -> "OrganizationKnowledgeSnapshot":
        import datetime as dt
        vers = platform_version_for("fabric", KNOWLEDGE_FEDERATION_VERSION)
        return cls(
            identity=generate_id(
                "ksnapshot", organization_id,
                str(federation_result.entities_found), scope=PlatformScope.ORGANIZATION,
            ),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="knowledge-federation",
                engine_version=KNOWLEDGE_FEDERATION_VERSION,
            ),
            organization_id=organization_id,
            total_entities=federation_result.entities_found,
            shared_entities=len(federation_result.shared_entities),
            unique_repos=len(repo_ids),
            total_conflicts=federation_result.conflicts_found,
            captured_at=dt.datetime.now(dt.UTC),
            repo_ids=repo_ids,
        )