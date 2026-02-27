"""
KnowledgeRegistry — entity and relationship store.

The KnowledgeRegistry is the mutable accumulator used during a single
knowledge generation run.  Capabilities register entities and
relationships into it; the KnowledgeEngine finalizes it into an
EngineeringKnowledgeContext.

Design contracts
----------------
No global state.  Each KnowledgeRegistry instance is independent.
Entity uniqueness:       entity_id is the deduplication key.
Relationship uniqueness: (source_id, type, target_id) triple is the key.
Deterministic IDs:       entity_ids and relationship_ids are hash-derived.
No mutable objects leaked: all returned objects are frozen.
Thread-safety:           Python's GIL + dict ops are atomic for single
                         reads/writes; no explicit locking required for
                         single-threaded TDD and CI workloads.

Performance Review
------------------
register_entity:          O(1) dict insertion + lookup.
get_entity:               O(1) dict lookup.
get_entities_by_type:     O(E) where E = entities of that type.
                          (Maintained per-type index: effectively O(k).)
get_by_capability:        O(k) where k = entities from that capability.
build_metrics:            O(1) — all counts are maintained incrementally.
build_snapshot:           O(C) where C = number of capabilities.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEntityType,
    KnowledgeMetrics,
    KnowledgeRelationshipType,
    KnowledgeSnapshot,
)

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.entity import KnowledgeEntity
    from venruk.intelligence.knowledge.observation import (
        KnowledgeObservation,
        KnowledgeRecommendation,
    )
    from venruk.intelligence.knowledge.relationship import KnowledgeRelationship


class KnowledgeRegistry:
    """
    Mutable accumulator for engineering knowledge objects.

    Used once per knowledge generation run.  After all capabilities have
    contributed, call build_metrics() and build_snapshot() to finalize,
    then pass to KnowledgeEngine.build_context().

    Usage
    -----
    registry = KnowledgeRegistry()
    registry.register_entity(entity)
    registry.register_relationship(rel)
    registry.register_observation(obs)
    registry.register_recommendation(rec)
    metrics  = registry.build_metrics()
    snapshot = registry.build_snapshot(scan_id)
    ctx      = engine.build_context(scan_id, registry)
    """

    def __init__(self) -> None:
        # Primary stores
        self._entities: dict[str, "KnowledgeEntity"] = {}
        self._relationships: dict[str, "KnowledgeRelationship"] = {}
        self._observations: list["KnowledgeObservation"] = []
        self._recommendations: list["KnowledgeRecommendation"] = []

        # Indexes for O(1)/O(k) lookups
        self._by_type: dict[str, list["KnowledgeEntity"]] = defaultdict(list)
        self._by_capability: dict[str, list["KnowledgeEntity"]] = defaultdict(list)
        self._rel_triples: set[tuple[str, str, str]] = set()

        # Deduplicate counters
        self._dup_entities: int = 0
        self._dup_relationships: int = 0

    # ── Entity registration ───────────────────────────────────────────────────

    def register_entity(self, entity: "KnowledgeEntity") -> bool:
        """
        Register a KnowledgeEntity.

        Returns True if accepted; False if a duplicate was rejected.
        Deduplication key: entity_id.
        On duplicate: the original is kept (first-writer wins).
        """
        if entity.entity_id in self._entities:
            self._dup_entities += 1
            return False
        self._entities[entity.entity_id] = entity
        self._by_type[entity.entity_type.value].append(entity)
        if entity.created_by:
            self._by_capability[entity.created_by].append(entity)
        return True

    def get_entity(self, entity_id: str) -> "KnowledgeEntity | None":
        return self._entities.get(entity_id)

    def get_entities_by_type(
        self, entity_type: KnowledgeEntityType
    ) -> list["KnowledgeEntity"]:
        return list(self._by_type.get(entity_type.value, []))

    def get_entities_by_capability(
        self, capability_id: str
    ) -> list["KnowledgeEntity"]:
        return list(self._by_capability.get(capability_id, []))

    def all_entities(self) -> list["KnowledgeEntity"]:
        return list(self._entities.values())

    @property
    def entity_count(self) -> int:
        return len(self._entities)

    # ── Relationship registration ─────────────────────────────────────────────

    def register_relationship(self, rel: "KnowledgeRelationship") -> bool:
        """
        Register a KnowledgeRelationship.

        Returns True if accepted; False if a duplicate was rejected.
        Deduplication key: (source_id, relationship_type, target_id) triple.
        """
        triple = (rel.source_id, rel.relationship_type.value, rel.target_id)
        if triple in self._rel_triples:
            self._dup_relationships += 1
            return False
        self._relationships[rel.relationship_id] = rel
        self._rel_triples.add(triple)
        return True

    def get_relationship(self, relationship_id: str) -> "KnowledgeRelationship | None":
        return self._relationships.get(relationship_id)

    def get_relationships_by_source(
        self, source_id: str
    ) -> list["KnowledgeRelationship"]:
        return [r for r in self._relationships.values() if r.source_id == source_id]

    def get_relationships_by_target(
        self, target_id: str
    ) -> list["KnowledgeRelationship"]:
        return [r for r in self._relationships.values() if r.target_id == target_id]

    def get_relationships_by_type(
        self, rel_type: KnowledgeRelationshipType
    ) -> list["KnowledgeRelationship"]:
        return [r for r in self._relationships.values() if r.relationship_type == rel_type]

    def all_relationships(self) -> list["KnowledgeRelationship"]:
        return list(self._relationships.values())

    @property
    def relationship_count(self) -> int:
        return len(self._relationships)

    # ── Observation / Recommendation registration ─────────────────────────────

    def register_observation(self, obs: "KnowledgeObservation") -> None:
        self._observations.append(obs)

    def register_recommendation(self, rec: "KnowledgeRecommendation") -> None:
        self._recommendations.append(rec)

    def all_observations(self) -> list["KnowledgeObservation"]:
        return list(self._observations)

    def all_recommendations(self) -> list["KnowledgeRecommendation"]:
        return list(self._recommendations)

    @property
    def observation_count(self) -> int:
        return len(self._observations)

    @property
    def recommendation_count(self) -> int:
        return len(self._recommendations)

    # ── Finalization ──────────────────────────────────────────────────────────

    def build_metrics(self) -> KnowledgeMetrics:
        """
        Produce an immutable KnowledgeMetrics snapshot.  O(1).

        graph_density = relationships / (entities * (entities - 1))
        Capped at 1.0.  0.0 when < 2 entities.
        """
        e = self.entity_count
        r = self.relationship_count
        if e >= 2:
            density = min(1.0, r / (e * (e - 1)))
        else:
            density = 0.0
        return KnowledgeMetrics(
            entity_count=e,
            relationship_count=r,
            observation_count=self.observation_count,
            recommendation_count=self.recommendation_count,
            graph_density=round(density, 6),
            duplicate_entities_rejected=self._dup_entities,
            duplicate_relationships_rejected=self._dup_relationships,
            capabilities_contributed=len(self._by_capability),
        )

    def build_snapshot(self, scan_id: str) -> KnowledgeSnapshot:
        """Produce an immutable provenance snapshot.  O(C)."""
        return KnowledgeSnapshot(
            scan_id=scan_id,
            knowledge_version=KNOWLEDGE_VERSION,
            entity_count=self.entity_count,
            relationship_count=self.relationship_count,
            observation_count=self.observation_count,
            recommendation_count=self.recommendation_count,
            produced_at=datetime.now(UTC),
            capabilities_contributed=tuple(sorted(self._by_capability.keys())),
        )
