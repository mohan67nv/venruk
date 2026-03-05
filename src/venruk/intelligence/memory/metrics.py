"""
GA-7B MemoryMetrics — performance metrics for a RepositoryMemory instance.

Tracks:
  - construction and merge performance
  - entity/edge/entry counts
  - similarity engine calls
  - reuse engine calls
  - index hit rates
  - memory footprint estimates

All fields default to zero. Metrics are additive: they represent
cumulative counters since RepositoryMemory instantiation.

Trust Review
------------
Metrics are operational metadata. No PII. No source code.
Metrics carry memory_version for schema evolution.

Performance
-----------
MemoryMetrics is a frozen dataclass: O(1) construction.
"""
from __future__ import annotations

from dataclasses import dataclass

from venruk.intelligence.memory.models import MEMORY_VERSION


@dataclass(frozen=True)
class MemoryMetrics:
    """
    Aggregated performance metrics for a RepositoryMemory lifecycle.

    Fields
    ------
    total_nodes:           unique entities in memory.
    total_edges:           relationship observations in memory.
    total_entries:         timeline entries across all entities.
    total_scans_merged:    number of merge_scan() calls completed.
    nodes_added_total:     cumulative nodes_added across all merges.
    nodes_updated_total:   cumulative nodes_updated across all merges.
    edges_added_total:     cumulative edges_added across all merges.
    avg_merge_time_ms:     average merge_scan() wall-clock time.
    max_merge_time_ms:     worst merge_scan() wall-clock time.
    similarity_calls:      number of similar_entities() calls.
    reuse_calls:           number of knowledge_reuse() calls.
    index_lookups:         number of index lookups performed.
    estimated_memory_bytes: approximate heap footprint.
    memory_version:        schema version.
    """
    total_nodes: int = 0
    total_edges: int = 0
    total_entries: int = 0
    total_scans_merged: int = 0
    nodes_added_total: int = 0
    nodes_updated_total: int = 0
    edges_added_total: int = 0
    avg_merge_time_ms: float = 0.0
    max_merge_time_ms: float = 0.0
    similarity_calls: int = 0
    reuse_calls: int = 0
    index_lookups: int = 0
    estimated_memory_bytes: int = 0
    memory_version: str = MEMORY_VERSION

    @property
    def total_changes(self) -> int:
        return self.nodes_added_total + self.nodes_updated_total + self.edges_added_total

    @property
    def has_activity(self) -> bool:
        return self.total_scans_merged > 0
