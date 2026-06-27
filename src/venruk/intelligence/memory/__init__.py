"""
GA-7B Repository Semantic Memory — public package interface.

This package provides the permanent institutional memory layer of Venruk.
It transforms ephemeral per-scan analysis into persistent engineering
knowledge that accumulates across scans.

Architectural position
----------------------
  Engineering Intelligence Orchestrator (GA-7A)
            ↓
  Repository Semantic Memory (GA-7B)   ← this package
    ├── Stable Entity Identity
    ├── Repository Memory
    ├── Persistent Semantic Graph
    ├── Semantic Index
    ├── Similarity Engine
    ├── Knowledge Reuse
    └── Memory Store

Consumer-facing entry point
----------------------------
  from venruk.intelligence.memory import RepositoryMemory

  memory = RepositoryMemory("repo-id")
  result = memory.merge_scan(scan_id="scan-1", knowledge_context=ekc)
  node   = memory.entity("lid.123456789")
  reuse  = memory.knowledge_reuse("jwt authentication")

Version constants
-----------------
  MEMORY_VERSION  = "memory/1.0"
  GRAPH_VERSION   = "graph/1.0"
  IDENTITY_VERSION = "identity/1.0"
"""
from venruk.intelligence.memory.diagnostics import (
    MergeDiagnostic,
    MemoryDiagnostics,
)
from venruk.intelligence.memory.graph import GraphSnapshot, PersistentSemanticGraph
from venruk.intelligence.memory.identity import IDENTITY_VERSION, StableEntityIdentity
from venruk.intelligence.memory.index import SemanticIndex
from venruk.intelligence.memory.memory import RepositoryMemory, RepositoryMemorySummary
from venruk.intelligence.memory.metrics import MemoryMetrics
from venruk.intelligence.memory.models import (
    GRAPH_VERSION,
    MEMORY_VERSION,
    MEMORY_ENGINE_VERSION,
    MemoryEdge,
    MemoryEntry,
    MemoryMergeResult,
    MemoryNode,
    MemoryState,
)
from venruk.intelligence.memory.reuse import KnowledgeReuseEngine, ReuseCandidate
from venruk.intelligence.memory.similarity import (
    SimilarityEngine,
    SimilarityResult,
    SimilarityScore,
)
from venruk.intelligence.memory.store import InMemoryStore, MemoryStore

__all__ = [
    # Version constants
    "MEMORY_VERSION",
    "GRAPH_VERSION",
    "MEMORY_ENGINE_VERSION",
    "IDENTITY_VERSION",
    # Identity
    "StableEntityIdentity",
    # Core models
    "MemoryNode",
    "MemoryEdge",
    "MemoryEntry",
    "MemoryState",
    "MemoryMergeResult",
    # Graph
    "PersistentSemanticGraph",
    "GraphSnapshot",
    # Index
    "SemanticIndex",
    # Similarity
    "SimilarityEngine",
    "SimilarityResult",
    "SimilarityScore",
    # Reuse
    "KnowledgeReuseEngine",
    "ReuseCandidate",
    # Store
    "MemoryStore",
    "InMemoryStore",
    # Main API
    "RepositoryMemory",
    "RepositoryMemorySummary",
    # Metrics & Diagnostics
    "MemoryMetrics",
    "MemoryDiagnostics",
    "MergeDiagnostic",
]
