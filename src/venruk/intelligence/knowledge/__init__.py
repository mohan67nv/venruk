"""
Engineering Knowledge Layer — GA-5D.

This package is the canonical long-term memory of Venruk.

Every current and future Repository Intelligence capability should
eventually emit immutable Engineering Knowledge objects instead of
isolated observations.

Architecture position
---------------------
Knowledge Graph
    ↓
Store
    ↓
IntelligenceContext
    ↓
RepositoryKnowledge
    ↓
RepositoryQueryEngine
    ↓
Repository Intelligence Engine
    ↓
Engineering Knowledge Layer        ← this package
    ↓
RepositoryPatternCapability (GA-5B)
RepositoryDNACapability     (GA-5C)
Future Capabilities

Platform invariants
-------------------
"No intelligence engine is allowed to perform repository traversal
if the Repository Query Engine already exposes the required knowledge."
All knowledge objects are O(N) to produce: zero filesystem I/O,
zero network I/O, zero AST parsing, zero graph rebuilding.

Public API
----------
Core models:
    KnowledgeEntityType, KnowledgeRelationshipType
    KnowledgeEvidence, KnowledgeMetrics, KnowledgeSnapshot
    KNOWLEDGE_VERSION

Entity:
    KnowledgeEntity

Relationship:
    KnowledgeRelationship

Observations:
    KnowledgeObservation, KnowledgeRecommendation

Registry:
    KnowledgeRegistry

Graph:
    KnowledgeGraph

Context:
    EngineeringKnowledgeContext

Engine:
    KnowledgeEngine
"""

from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
from venruk.intelligence.knowledge.engine import KnowledgeEngine
from venruk.intelligence.knowledge.entity import KnowledgeEntity
from venruk.intelligence.knowledge.graph import KnowledgeGraph
from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION,
    KnowledgeEntityType,
    KnowledgeEvidence,
    KnowledgeMetrics,
    KnowledgeRelationshipType,
    KnowledgeSnapshot,
)
from venruk.intelligence.knowledge.observation import (
    KnowledgeObservation,
    KnowledgeRecommendation,
)
from venruk.intelligence.knowledge.registry import KnowledgeRegistry
from venruk.intelligence.knowledge.relationship import KnowledgeRelationship

__all__ = [
    # Constants
    "KNOWLEDGE_VERSION",
    # Enums
    "KnowledgeEntityType",
    "KnowledgeRelationshipType",
    # Core models
    "KnowledgeEvidence",
    "KnowledgeMetrics",
    "KnowledgeSnapshot",
    # Entity
    "KnowledgeEntity",
    # Relationship
    "KnowledgeRelationship",
    # Observations
    "KnowledgeObservation",
    "KnowledgeRecommendation",
    # Registry
    "KnowledgeRegistry",
    # Graph
    "KnowledgeGraph",
    # Context
    "EngineeringKnowledgeContext",
    # Engine
    "KnowledgeEngine",
]
