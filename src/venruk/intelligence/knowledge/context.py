"""
EngineeringKnowledgeContext — the canonical context for future intelligence engines.

This frozen dataclass is the single object future intelligence engines
receive.  It bundles all knowledge-layer state: the mutable registry
(now read-only by convention), the computed graph, metrics, and provenance
snapshot.

Design contracts
----------------
Frozen: reference fields cannot be reassigned after construction.
Registry convention: treat the registry as read-only once the context
  is constructed.  No capability should mutate a registry after
  KnowledgeEngine.build_context() completes.
Backend-independent: no filesystem, database, or network references.

Trust Review
------------
Auditable:  snapshot.produced_at + knowledge_version.
Immutable:  frozen dataclass; registry treated as read-only.
Versioned:  snapshot.knowledge_version.
Privacy:    no source code; no PII.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeMetrics,
    KnowledgeSnapshot,
)

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.graph import KnowledgeGraph
    from venruk.intelligence.knowledge.registry import KnowledgeRegistry


@dataclass(frozen=True)
class EngineeringKnowledgeContext:
    """
    Canonical context for Engineering Intelligence engines.

    Future engines (Knowledge Reuse, AI Code Churn, Evolution,
    Architecture Discovery, Compliance, AI Copilot) should receive
    this context instead of constructing their own state.

    Fields
    ------
    scan_id:
        Source scan this knowledge was derived from.
    registry:
        The populated KnowledgeRegistry.  Treat as read-only.
    graph:
        Immutable KnowledgeGraph built from the registry.
    metrics:
        Immutable KnowledgeMetrics snapshot.
    snapshot:
        Immutable provenance record.
    knowledge_version:
        Current schema version.
    """
    scan_id: str
    registry: "KnowledgeRegistry"
    graph: "KnowledgeGraph"
    metrics: KnowledgeMetrics
    snapshot: KnowledgeSnapshot
    knowledge_version: str = KNOWLEDGE_VERSION

    # ── Convenience delegation properties ─────────────────────────────────────

    @property
    def entity_count(self) -> int:
        return self.metrics.entity_count

    @property
    def relationship_count(self) -> int:
        return self.metrics.relationship_count

    @property
    def observation_count(self) -> int:
        return self.metrics.observation_count

    @property
    def recommendation_count(self) -> int:
        return self.metrics.recommendation_count

    @property
    def is_empty(self) -> bool:
        return self.entity_count == 0

    def summary(self) -> str:
        return (
            f"EngineeringKnowledgeContext("
            f"scan_id={self.scan_id!r}, "
            f"entities={self.entity_count}, "
            f"relationships={self.relationship_count}, "
            f"observations={self.observation_count}, "
            f"recommendations={self.recommendation_count})"
        )
