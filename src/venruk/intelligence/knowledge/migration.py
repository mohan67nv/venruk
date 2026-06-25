"""GA-7.2B — Knowledge Engine Platform Core Migration Wrapper.

Demonstrates KnowledgeContext and KnowledgeMetrics migrated to Platform Core.
Original models remain unchanged.

Discovery: Knowledge engine needs PlatformMetrics for timing/entity tracking.
KnowledgeContext is a result — inherits PlatformResult.
KnowledgeMetrics is pure metrics — inherits PlatformMetrics.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult,
    PlatformMetrics,
    PlatformVersion,
    PlatformProvenance,
    PlatformTimer,
    platform_version_for,
    generate_id,
)

from venruk.intelligence.knowledge.models import KNOWLEDGE_VERSION


@dataclass(frozen=True)
class KnowledgeContextV2(PlatformResult):
    """
    Migrated KnowledgeContext — inherits PlatformResult.

    All trust metadata auto-populated. Engine-specific fields preserved.
    """
    entity_count: int = 0
    relationship_count: int = 0
    observation_count: int = 0
    recommendation_count: int = 0
    knowledge_version: str = KNOWLEDGE_VERSION
    knowledge_entities: tuple[Any, ...] = ()
    knowledge_relationships: tuple[Any, ...] = ()
    knowledge_observations: tuple[Any, ...] = ()

    @classmethod
    def build(
        cls,
        scan_id: str = "",
        repo_id: str = "",
        entity_count: int = 0,
        relationship_count: int = 0,
        observation_count: int = 0,
        recommendation_count: int = 0,
        entities: tuple[Any, ...] = (),
        relationships: tuple[Any, ...] = (),
        observations: tuple[Any, ...] = (),
        timer: PlatformTimer | None = None,
    ) -> "KnowledgeContextV2":
        vers = platform_version_for("knowledge", KNOWLEDGE_VERSION)
        prov = PlatformProvenance(
            engine_name="knowledge",
            engine_version=KNOWLEDGE_VERSION,
        )
        return cls(
            identity=generate_id("ctx", scan_id or "default"),
            version=vers,
            provenance=prov,
            scan_id=scan_id,
            repo_id=repo_id,
            metrics=PlatformMetrics(
                total_time_ms=timer.elapsed_ms if timer else 0.0,
                object_allocations=entity_count + relationship_count,
            ),
            entity_count=entity_count,
            relationship_count=relationship_count,
            observation_count=observation_count,
            recommendation_count=recommendation_count,
            knowledge_version=KNOWLEDGE_VERSION,
            knowledge_entities=entities,
            knowledge_relationships=relationships,
            knowledge_observations=observations,
        )

    @property
    def is_empty(self) -> bool:
        return self.entity_count == 0


@dataclass(frozen=True)
class KnowledgeMetricsV2(PlatformMetrics):
    """
    Migrated KnowledgeMetrics — inherits PlatformMetrics.

    Extends base metrics with knowledge-specific counters.
    """
    entity_count: int = 0
    relationship_count: int = 0
    observation_count: int = 0
    graph_density: float = 0.0
    knowledge_generation_time_ms: float = 0.0
    duplicate_entities_rejected: int = 0
    duplicate_relationships_rejected: int = 0
    capabilities_contributed: int = 0