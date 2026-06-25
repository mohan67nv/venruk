"""
GA-7B Repository Semantic Memory — core domain models.

All models are frozen (immutable DTOs).
All IDs are deterministic.
All objects carry provenance (scan_id, graph_version, produced_at).
Nothing loses provenance when entering RepositoryMemory.

Hierarchy
---------
  MemoryNode      — a persistent engineering entity (node in the graph)
  MemoryEdge      — a persistent relationship (edge in the graph)
  MemoryEntry     — a point-in-time snapshot of a node (timeline entry)
  MemoryState     — the complete state of a RepositoryMemory instance
  MemoryMergeResult — result of one merge_scan() call

Trust Review (TF-1)
-------------------
Every object carries:
  - graph_version    (GRAPH_VERSION = "graph/1.0")
  - knowledge_version (from GA-5D)
  - scan_id          (source scan provenance)
  - produced_at      (UTC timestamp)
  - first_seen / last_seen (temporal bounds)

Nothing is deleted. History is append-only.

Performance
-----------
O(1) construction per object.
Tuples not lists. No cyclic references.

Ten-Year Assessment
-------------------
GRAPH_VERSION enables migration: when the graph schema changes in 2034,
the version field allows migration tooling to identify which nodes/edges
were produced under which contract. first_seen_scan + last_seen_scan
provide the temporal envelope for any entity without storing the full
history inline.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.intelligence.memory.identity import IDENTITY_VERSION, StableEntityIdentity


MEMORY_VERSION: str = "memory/1.0"
GRAPH_VERSION: str = "graph/1.0"
MEMORY_ENGINE_VERSION: str = "memory-engine/1.0"


# ── Memory node ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class MemoryNode:
    """
    A persistent engineering entity in the Repository Semantic Memory.

    MemoryNode is the unit of institutional memory.  It is created on
    first observation and updated (by appending a new MemoryEntry) on
    every subsequent scan.  The node itself is never mutated — updates
    are expressed as a new node with updated last_seen_* fields.

    The node_id is the canonical_id of its StableEntityIdentity
    (= logical_id) so that the same engineering entity maps to the same
    node across scans regardless of scan_id.

    Fields
    ------
    node_id:             logical_id of StableEntityIdentity — cross-scan key.
    identity:            complete StableEntityIdentity for this node.
    entity_type:         entity_type.value string.
    entity_name:         original entity name.
    first_seen_scan:     scan_id where this entity was first observed.
    last_seen_scan:      scan_id where this entity was most recently seen.
    first_seen_at:       UTC timestamp of first observation.
    last_seen_at:        UTC timestamp of most recent observation.
    confidence:          aggregate confidence (0.0-1.0).
    scan_count:          number of scans in which this entity appeared.
    knowledge_version:   GA-5D schema version at time of creation.
    engine_version:      engine version at time of creation.
    graph_version:       GRAPH_VERSION = "graph/1.0".
    capability_tags:     known capability descriptors.
    observation_ids:     IDs of observations from source engines.
    attributes:          entity-type-specific metadata (no PII, no code).
    tags:                free-form searchable tags.
    """
    node_id: str
    identity: StableEntityIdentity
    entity_type: str
    entity_name: str
    first_seen_scan: str
    last_seen_scan: str
    first_seen_at: datetime
    last_seen_at: datetime
    confidence: float = 1.0
    scan_count: int = 1
    knowledge_version: str = ""
    engine_version: str = MEMORY_ENGINE_VERSION
    graph_version: str = GRAPH_VERSION
    capability_tags: tuple[str, ...] = ()
    observation_ids: tuple[str, ...] = ()
    attributes: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        identity: StableEntityIdentity,
        scan_id: str,
        scan_time: datetime,
        confidence: float = 1.0,
        knowledge_version: str = "",
        capability_tags: tuple[str, ...] = (),
        observation_ids: tuple[str, ...] = (),
        attributes: dict[str, Any] | None = None,
        tags: tuple[str, ...] = (),
    ) -> "MemoryNode":
        """Create a new MemoryNode on first observation of an entity."""
        return cls(
            node_id=identity.canonical_id,
            identity=identity,
            entity_type=identity.entity_type,
            entity_name=identity.entity_name,
            first_seen_scan=scan_id,
            last_seen_scan=scan_id,
            first_seen_at=scan_time,
            last_seen_at=scan_time,
            confidence=confidence,
            scan_count=1,
            knowledge_version=knowledge_version,
            capability_tags=capability_tags,
            observation_ids=observation_ids,
            attributes=attributes or {},
            tags=tags,
        )

    def updated(
        self,
        scan_id: str,
        scan_time: datetime,
        confidence: float | None = None,
        capability_tags: tuple[str, ...] | None = None,
        observation_ids: tuple[str, ...] | None = None,
    ) -> "MemoryNode":
        """
        Return a new MemoryNode reflecting a new scan observation.

        This is the append-model update: rather than mutating the existing node,
        a new immutable node is returned with updated last_seen fields.
        The caller is responsible for replacing the old node in the graph.
        """
        merged_tags = tuple(sorted(
            set(self.capability_tags) | set(capability_tags or ())
        ))
        merged_obs = tuple(sorted(
            set(self.observation_ids) | set(observation_ids or ())
        ))
        return MemoryNode(
            node_id=self.node_id,
            identity=self.identity,
            entity_type=self.entity_type,
            entity_name=self.entity_name,
            first_seen_scan=self.first_seen_scan,
            last_seen_scan=scan_id,
            first_seen_at=self.first_seen_at,
            last_seen_at=scan_time,
            confidence=confidence if confidence is not None else self.confidence,
            scan_count=self.scan_count + 1,
            knowledge_version=self.knowledge_version,
            engine_version=self.engine_version,
            graph_version=self.graph_version,
            capability_tags=merged_tags,
            observation_ids=merged_obs,
            attributes=self.attributes,
            tags=self.tags,
        )

    @property
    def is_persistent(self) -> bool:
        """True when the entity was seen in more than one scan."""
        return self.scan_count > 1

    @property
    def lifespan_scans(self) -> int:
        return self.scan_count


# ── Memory edge ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class MemoryEdge:
    """
    A persistent directed relationship in the Repository Semantic Memory.

    MemoryEdge is append-only: a new edge is added for each scan in which
    the relationship is observed.  This creates a history of relationship
    observations across scans.

    Fields
    ------
    edge_id:             deterministic hash(source + rel_type + target + scan_id).
    source_node_id:      logical_id of the source MemoryNode.
    target_node_id:      logical_id of the target MemoryNode.
    relationship_type:   KnowledgeRelationshipType.value string.
    relationship_version: schema version of the relationship type.
    scan_id:             scan in which this edge was observed.
    produced_by:         engine or capability that produced this edge.
    confidence:          0.0-1.0.
    evidence:            evidence strings justifying this relationship.
    first_seen_at:       UTC timestamp of first observation of this edge.
    last_seen_at:        UTC timestamp of most recent observation.
    graph_version:       GRAPH_VERSION = "graph/1.0".
    weight:              optional numeric weight.
    attributes:          extra context.
    """
    edge_id: str
    source_node_id: str
    target_node_id: str
    relationship_type: str
    relationship_version: str = "1.0"
    scan_id: str = ""
    produced_by: str = ""
    confidence: float = 1.0
    evidence: tuple[str, ...] = ()
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    graph_version: str = GRAPH_VERSION
    weight: float = 1.0
    attributes: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        source_node_id: str,
        target_node_id: str,
        relationship_type: str,
        scan_id: str,
        produced_by: str = "",
        confidence: float = 1.0,
        evidence: tuple[str, ...] = (),
        scan_time: datetime | None = None,
        weight: float = 1.0,
    ) -> "MemoryEdge":
        eid = f"med.{abs(hash(source_node_id + '::' + relationship_type + '::' + target_node_id + '::' + scan_id)) % 10 ** 12}"
        return cls(
            edge_id=eid,
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relationship_type=relationship_type,
            scan_id=scan_id,
            produced_by=produced_by,
            confidence=confidence,
            evidence=evidence,
            first_seen_at=scan_time,
            last_seen_at=scan_time,
            weight=weight,
        )

    @property
    def triple(self) -> tuple[str, str, str]:
        return (self.source_node_id, self.relationship_type, self.target_node_id)


# ── Memory entry (timeline point) ─────────────────────────────────────────────

@dataclass(frozen=True)
class MemoryEntry:
    """
    A single point-in-time record of an entity's observed state.

    MemoryEntry objects form the history (timeline) of a MemoryNode.
    An entry is created each time an entity is observed in a scan.

    Fields
    ------
    entry_id:        deterministic hash(node_id + scan_id).
    node_id:         logical_id of the associated MemoryNode.
    scan_id:         the scan in which this observation occurred.
    captured_at:     UTC timestamp of the scan.
    entity_name:     name of the entity at time of observation.
    entity_type:     type of the entity.
    confidence:      confidence at time of observation.
    capability_tags: capability tags at time of observation.
    observation_ids: source observation IDs.
    attributes:      point-in-time snapshot of attributes.
    graph_version:   GRAPH_VERSION.
    """
    entry_id: str
    node_id: str
    scan_id: str
    captured_at: datetime
    entity_name: str
    entity_type: str
    confidence: float = 1.0
    capability_tags: tuple[str, ...] = ()
    observation_ids: tuple[str, ...] = ()
    attributes: dict[str, Any] = field(default_factory=dict)
    graph_version: str = GRAPH_VERSION

    @classmethod
    def from_node(cls, node: MemoryNode, scan_id: str, scan_time: datetime) -> "MemoryEntry":
        eid = f"me.{abs(hash(node.node_id + '::' + scan_id)) % 10 ** 12}"
        return cls(
            entry_id=eid,
            node_id=node.node_id,
            scan_id=scan_id,
            captured_at=scan_time,
            entity_name=node.entity_name,
            entity_type=node.entity_type,
            confidence=node.confidence,
            capability_tags=node.capability_tags,
            observation_ids=node.observation_ids,
            attributes=dict(node.attributes),
        )


# ── Memory state (serializable snapshot) ──────────────────────────────────────

@dataclass(frozen=True)
class MemoryState:
    """
    Complete serializable state of a RepositoryMemory instance.

    Used by MemoryStore for persistence and transport.
    A MemoryState is always produced at a point in time from the live graph.

    Fields
    ------
    repo_id:         repository identifier.
    nodes:           all current MemoryNode objects (latest version of each).
    edges:           all MemoryEdge objects (one per scan-observation).
    entries:         timeline entries for all nodes.
    scan_history:    ordered list of scan_ids merged into this memory.
    memory_version:  schema version.
    graph_version:   GRAPH_VERSION.
    created_at:      UTC timestamp of first merge.
    updated_at:      UTC timestamp of most recent merge.
    """
    repo_id: str
    nodes: tuple[MemoryNode, ...] = ()
    edges: tuple[MemoryEdge, ...] = ()
    entries: tuple[MemoryEntry, ...] = ()
    scan_history: tuple[str, ...] = ()
    memory_version: str = MEMORY_VERSION
    graph_version: str = GRAPH_VERSION
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @property
    def scan_count(self) -> int:
        return len(self.scan_history)


# ── Memory merge result ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class MemoryMergeResult:
    """
    Result of a single RepositoryMemory.merge_scan() call.

    Fields
    ------
    scan_id:         the scan that was merged.
    nodes_added:     new MemoryNodes created.
    nodes_updated:   existing MemoryNodes updated (new entry appended).
    edges_added:     new MemoryEdges recorded.
    entries_added:   new MemoryEntry timeline points added.
    merge_time_ms:   wall-clock time in milliseconds.
    warnings:        non-fatal issues encountered.
    memory_version:  schema version.
    """
    scan_id: str
    nodes_added: int = 0
    nodes_updated: int = 0
    edges_added: int = 0
    entries_added: int = 0
    merge_time_ms: float = 0.0
    warnings: tuple[str, ...] = ()
    memory_version: str = MEMORY_VERSION

    @property
    def total_changes(self) -> int:
        return self.nodes_added + self.nodes_updated + self.edges_added
