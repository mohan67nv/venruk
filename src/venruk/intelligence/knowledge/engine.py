"""
KnowledgeEngine — orchestrator for the Engineering Knowledge Layer.

KnowledgeEngine is the entry point for building an
EngineeringKnowledgeContext.  It:

1. Creates a fresh KnowledgeRegistry.
2. Accepts entity, relationship, observation, and recommendation
   contributions from capabilities.
3. Ingests RepositoryObservation objects from existing capabilities
   (GA-5B, GA-5C) without rewriting them — backward compatible.
4. Finalizes the context by building KnowledgeGraph, KnowledgeMetrics,
   and KnowledgeSnapshot.

Design contracts
----------------
Stateless: KnowledgeEngine holds no per-run state.
Each call to build_context() produces a fresh EngineeringKnowledgeContext.
All GA-5B / GA-5C outputs remain valid: ingest_observations()
  bridges the old RepositoryObservation contract into the new layer.

Performance Review
------------------
build_context:         O(E + R) — graph construction only.
ingest_observations:   O(N) — single pass over observation list.
ingest_entities:       O(E) — register_entity is O(1) each.
Zero I/O: no filesystem, no network, no AST.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
from venruk.intelligence.knowledge.entity import KnowledgeEntity
from venruk.intelligence.knowledge.graph import KnowledgeGraph
from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEntityType,
    KnowledgeEvidence,
)
from venruk.intelligence.knowledge.observation import (
    KnowledgeObservation,
    KnowledgeRecommendation,
)
from venruk.intelligence.knowledge.registry import KnowledgeRegistry

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.relationship import KnowledgeRelationship


class KnowledgeEngine:
    """
    Orchestrator for the Engineering Knowledge Layer.

    Usage
    -----
    engine   = KnowledgeEngine()
    registry = engine.create_registry()

    # Capabilities contribute entities
    engine.ingest_observations(observations, capability_id, registry)
    engine.ingest_entities(entities, registry)

    # Finalize
    ctx = engine.build_context(scan_id, registry)
    """

    KNOWLEDGE_VERSION: str = KNOWLEDGE_VERSION
    ENGINE_VERSION: str = "knowledge-engine/1.0"

    def create_registry(self) -> KnowledgeRegistry:
        """Create a fresh, empty KnowledgeRegistry."""
        return KnowledgeRegistry()

    def build_context(
        self,
        scan_id: str,
        registry: KnowledgeRegistry,
    ) -> EngineeringKnowledgeContext:
        """
        Finalize the registry into an immutable EngineeringKnowledgeContext.

        Builds KnowledgeGraph, KnowledgeMetrics, and KnowledgeSnapshot.
        After this call, treat the registry as read-only.

        Time: O(E + R).  Memory: O(E + R) for the graph adjacency lists.
        """
        start = time.monotonic()
        graph = KnowledgeGraph.from_registry(registry)
        elapsed_ms = (time.monotonic() - start) * 1000.0
        metrics = registry.build_metrics()
        # Inject timing into metrics (additive replacement)
        from venruk.intelligence.knowledge.models import KnowledgeMetrics
        metrics = KnowledgeMetrics(
            entity_count=metrics.entity_count,
            relationship_count=metrics.relationship_count,
            observation_count=metrics.observation_count,
            recommendation_count=metrics.recommendation_count,
            graph_density=metrics.graph_density,
            knowledge_generation_time_ms=round(elapsed_ms, 3),
            duplicate_entities_rejected=metrics.duplicate_entities_rejected,
            duplicate_relationships_rejected=metrics.duplicate_relationships_rejected,
            capabilities_contributed=metrics.capabilities_contributed,
        )
        snapshot = registry.build_snapshot(scan_id)
        return EngineeringKnowledgeContext(
            scan_id=scan_id,
            registry=registry,
            graph=graph,
            metrics=metrics,
            snapshot=snapshot,
        )

    # ── Ingestion helpers ─────────────────────────────────────────────────────

    def ingest_entities(
        self,
        entities: list[KnowledgeEntity],
        registry: KnowledgeRegistry,
    ) -> int:
        """
        Register a list of KnowledgeEntity objects.
        Returns the count of successfully registered (non-duplicate) entities.
        O(N).
        """
        accepted = 0
        for entity in entities:
            if registry.register_entity(entity):
                accepted += 1
        return accepted

    def ingest_relationships(
        self,
        relationships: list["KnowledgeRelationship"],
        registry: KnowledgeRegistry,
    ) -> int:
        """
        Register a list of KnowledgeRelationship objects.
        Returns accepted count.  O(N).
        """
        from venruk.intelligence.knowledge.relationship import KnowledgeRelationship
        accepted = 0
        for rel in relationships:
            if isinstance(rel, KnowledgeRelationship):
                if registry.register_relationship(rel):
                    accepted += 1
        return accepted

    def ingest_observations(
        self,
        observations: list[Any],
        capability_id: str,
        registry: KnowledgeRegistry,
    ) -> int:
        """
        Bridge GA-5B / GA-5C RepositoryObservation outputs into the
        Knowledge Layer without rewriting existing capabilities.

        Accepts:
        - KnowledgeObservation  — registered directly.
        - KnowledgeRecommendation — registered directly.
        - RepositoryObservation — converted to KnowledgeObservation.
        - Any other object with .title and .description — wrapped.

        Returns count of KnowledgeObservation objects registered.
        O(N). Zero I/O.
        """
        from venruk.intelligence.knowledge.models import KnowledgeEntityType

        registered = 0
        for obs in observations:
            if isinstance(obs, KnowledgeObservation):
                registry.register_observation(obs)
                registered += 1
            elif isinstance(obs, KnowledgeRecommendation):
                registry.register_recommendation(obs)
            else:
                # Wrap RepositoryObservation (or any compatible duck type)
                title = getattr(obs, "title", str(obs))
                description = getattr(obs, "description", "")
                kind = getattr(obs, "kind", None)
                kind_val = kind.value if hasattr(kind, "value") else str(kind or "observation")
                severity = getattr(obs, "severity", "info")
                confidence = getattr(obs, "confidence", 1.0)

                k_obs = KnowledgeObservation.build(
                    kind=kind_val,
                    title=title,
                    description=description,
                    capability_id=capability_id,
                    confidence=confidence,
                    severity=severity,
                    produced_at=datetime.now(UTC),
                )
                registry.register_observation(k_obs)

                # Also register an entity for each wrapped observation
                # so the knowledge graph can reference it later.
                entity = KnowledgeEntity.build(
                    entity_type=KnowledgeEntityType.REPOSITORY_TRAIT,
                    name=title[:120],  # truncate for key stability
                    capability_id=capability_id,
                    confidence=confidence,
                    evidence=(
                        KnowledgeEvidence.build(
                            "observation_bridge",
                            title[:60],
                            capability_id=capability_id,
                        ),
                    ),
                    produced_at=datetime.now(UTC),
                )
                registry.register_entity(entity)
                registered += 1
        return registered
