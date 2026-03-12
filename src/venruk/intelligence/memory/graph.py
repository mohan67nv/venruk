"""
GA-7B PersistentSemanticGraph — append-only graph with full provenance.

Architectural contract
----------------------
APPEND-ONLY: nodes and edges are never deleted.
IMMUTABLE SNAPSHOTS: snapshot() returns a frozen view of graph state.
VERSIONED: every node/edge carries graph_version.
PROVENANCE: every node/edge carries scan_id, engine, and timestamp.

Node identity
-------------
Nodes are keyed by their `node_id` (= StableEntityIdentity.canonical_id =
logical_id).  Multiple scans referencing the same logical entity update the
single node (via MemoryNode.updated()) rather than creating duplicates.

Edge accumulation
-----------------
Edges are append-only: each observation of a relationship in a scan creates
a new MemoryEdge (with scan_id).  This gives a full relationship timeline.

Performance
-----------
add_node():     O(1) amortized dict insertion.
add_edge():     O(1) amortized.
node(id):       O(1) dict lookup.
neighbors(id):  O(k) where k = neighbor count.
snapshot():     O(N + E) to freeze current state.
Construction:   O(1).

Ten-Year Assessment
-------------------
The append-only model is correct for a decade because:
1. Storage is cheap — edges and timeline entries grow linearly with scans.
2. History is invaluable — "when did this vulnerability first appear?" requires it.
3. Immutability enables distributed replication and audit trails.
4. Frozen snapshots enable reproducible analyses at any point in time.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from venruk.intelligence.memory.models import (
    GRAPH_VERSION,
    MEMORY_VERSION,
    MemoryEdge,
    MemoryEntry,
    MemoryNode,
    MemoryState,
)


class GraphSnapshot:
    """
    Immutable point-in-time snapshot of the PersistentSemanticGraph.

    Created by PersistentSemanticGraph.snapshot().  All collections are
    frozen tuples; the snapshot never reflects later mutations to the
    source graph.
    """

    def __init__(
        self,
        nodes: tuple[MemoryNode, ...],
        edges: tuple[MemoryEdge, ...],
        entries: tuple[MemoryEntry, ...],
        scan_history: tuple[str, ...],
        snapshot_at: datetime,
        graph_version: str = GRAPH_VERSION,
    ) -> None:
        self._nodes = nodes
        self._edges = edges
        self._entries = entries
        self._scan_history = scan_history
        self._snapshot_at = snapshot_at
        self._graph_version = graph_version
        # Build fast lookup indexes
        self._node_index: dict[str, MemoryNode] = {n.node_id: n for n in nodes}
        self._edges_by_source: dict[str, list[MemoryEdge]] = {}
        self._edges_by_target: dict[str, list[MemoryEdge]] = {}
        for edge in edges:
            self._edges_by_source.setdefault(edge.source_node_id, []).append(edge)
            self._edges_by_target.setdefault(edge.target_node_id, []).append(edge)

    @property
    def nodes(self) -> tuple[MemoryNode, ...]:
        return self._nodes

    @property
    def edges(self) -> tuple[MemoryEdge, ...]:
        return self._edges

    @property
    def entries(self) -> tuple[MemoryEntry, ...]:
        return self._entries

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return len(self._edges)

    @property
    def snapshot_at(self) -> datetime:
        return self._snapshot_at

    def node(self, node_id: str) -> MemoryNode | None:
        return self._node_index.get(node_id)

    def outgoing_edges(self, node_id: str) -> tuple[MemoryEdge, ...]:
        return tuple(self._edges_by_source.get(node_id, []))

    def incoming_edges(self, node_id: str) -> tuple[MemoryEdge, ...]:
        return tuple(self._edges_by_target.get(node_id, []))

    def neighbors(self, node_id: str) -> tuple[MemoryNode, ...]:
        """All nodes reachable via outgoing edges from node_id."""
        return tuple(
            n for e in self.outgoing_edges(node_id)
            if (n := self._node_index.get(e.target_node_id)) is not None
        )


class PersistentSemanticGraph:
    """
    Append-only, provenance-aware semantic graph for RepositoryMemory.

    The graph accumulates nodes and edges across scans.
    Nodes are keyed by logical_id (StableEntityIdentity.canonical_id).
    Edges are append-only (one record per scan-observation).
    Timeline entries record point-in-time states for each node.

    Thread safety: NOT thread-safe. External synchronization required
    for concurrent writes (planned: GA-9 distributed memory layer).

    Usage
    -----
    ::

        graph = PersistentSemanticGraph()
        node = graph.add_node(identity, scan_id="scan-1", scan_time=datetime.now(UTC))
        edge = graph.add_edge(src_id, tgt_id, "depends_on", scan_id="scan-1")
        snap = graph.snapshot()
        snap.node(node.node_id)  # O(1) lookup
    """

    def __init__(self) -> None:
        # node_id → MemoryNode (always the latest version)
        self._nodes: dict[str, MemoryNode] = {}
        # All edges ever recorded (append-only list)
        self._edges: list[MemoryEdge] = []
        # All timeline entries (append-only)
        self._entries: list[MemoryEntry] = []
        # Pre-built adjacency indexes for O(1) outgoing/incoming lookups
        self._edges_by_source: dict[str, list[MemoryEdge]] = {}
        self._edges_by_target: dict[str, list[MemoryEdge]] = {}
        # Ordered scan history
        self._scan_history: list[str] = []

    # ── Node operations ────────────────────────────────────────────────────────

    def add_node(
        self,
        identity: "StableEntityIdentity",  # type: ignore[name-defined]
        scan_id: str,
        scan_time: datetime | None = None,
        confidence: float = 1.0,
        knowledge_version: str = "",
        capability_tags: tuple[str, ...] = (),
        observation_ids: tuple[str, ...] = (),
        attributes: dict[str, Any] | None = None,
        tags: tuple[str, ...] = (),
    ) -> MemoryNode:
        """
        Add or update a node in the graph.

        If a node with the same canonical_id already exists, it is updated
        (last_seen_scan, last_seen_at, capability_tags merged, scan_count +1).
        Otherwise a new node is created.

        Returns the current (possibly updated) MemoryNode.

        Performance: O(1) amortized.
        """
        ts = scan_time or datetime.now(UTC)
        node_id = identity.canonical_id

        if node_id in self._nodes:
            existing = self._nodes[node_id]
            updated = existing.updated(
                scan_id=scan_id,
                scan_time=ts,
                confidence=confidence,
                capability_tags=capability_tags,
                observation_ids=observation_ids,
            )
            self._nodes[node_id] = updated
            entry = MemoryEntry.from_node(updated, scan_id, ts)
            self._entries.append(entry)
            return updated
        else:
            node = MemoryNode.build(
                identity=identity,
                scan_id=scan_id,
                scan_time=ts,
                confidence=confidence,
                knowledge_version=knowledge_version,
                capability_tags=capability_tags,
                observation_ids=observation_ids,
                attributes=attributes,
                tags=tags,
            )
            self._nodes[node_id] = node
            entry = MemoryEntry.from_node(node, scan_id, ts)
            self._entries.append(entry)
            return node

    # ── Edge operations ────────────────────────────────────────────────────────

    def add_edge(
        self,
        source_node_id: str,
        target_node_id: str,
        relationship_type: str,
        scan_id: str,
        produced_by: str = "",
        confidence: float = 1.0,
        evidence: tuple[str, ...] = (),
        scan_time: datetime | None = None,
        weight: float = 1.0,
    ) -> MemoryEdge:
        """
        Append a new edge observation to the graph.

        Edges are append-only: the same source→target→type triple may appear
        multiple times (once per scan). This preserves the full relationship
        history.

        Performance: O(1) amortized (list append + hash construction).
        """
        ts = scan_time or datetime.now(UTC)
        edge = MemoryEdge.build(
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relationship_type=relationship_type,
            scan_id=scan_id,
            produced_by=produced_by,
            confidence=confidence,
            evidence=evidence,
            scan_time=ts,
            weight=weight,
        )
        self._edges.append(edge)
        # Maintain O(1) adjacency indexes
        self._edges_by_source.setdefault(source_node_id, []).append(edge)
        self._edges_by_target.setdefault(target_node_id, []).append(edge)
        return edge

    # ── Scan registration ──────────────────────────────────────────────────────

    def register_scan(self, scan_id: str) -> None:
        """Record that a scan has been merged. Idempotent."""
        if scan_id not in self._scan_history:
            self._scan_history.append(scan_id)

    # ── Query ──────────────────────────────────────────────────────────────────

    def node(self, node_id: str) -> MemoryNode | None:
        """O(1) lookup by node_id (canonical_id / logical_id)."""
        return self._nodes.get(node_id)

    def all_nodes(self) -> tuple[MemoryNode, ...]:
        return tuple(self._nodes.values())

    def all_edges(self) -> tuple[MemoryEdge, ...]:
        return tuple(self._edges)

    def outgoing_edges(self, node_id: str) -> tuple[MemoryEdge, ...]:
        """O(1) lookup — edges where node_id is the source. Uses pre-built index."""
        return tuple(self._edges_by_source.get(node_id, []))

    def incoming_edges(self, node_id: str) -> tuple[MemoryEdge, ...]:
        """O(1) lookup — edges where node_id is the target. Uses pre-built index."""
        return tuple(self._edges_by_target.get(node_id, []))

    def all_entries(self) -> tuple[MemoryEntry, ...]:
        return tuple(self._entries)

    def entries_for_node(self, node_id: str) -> tuple[MemoryEntry, ...]:
        """All timeline entries for a given node_id.  O(E) worst case."""
        return tuple(e for e in self._entries if e.node_id == node_id)

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return len(self._edges)

    @property
    def scan_history(self) -> tuple[str, ...]:
        return tuple(self._scan_history)

    # ── Snapshot ───────────────────────────────────────────────────────────────

    def snapshot(self) -> GraphSnapshot:
        """
        Return an immutable snapshot of the current graph state.

        O(N + E): freezes all nodes and edges into tuples.
        The snapshot is independent: future mutations to the live graph
        do not affect it.
        """
        return GraphSnapshot(
            nodes=tuple(self._nodes.values()),
            edges=tuple(self._edges),
            entries=tuple(self._entries),
            scan_history=tuple(self._scan_history),
            snapshot_at=datetime.now(UTC),
        )

    def to_state(self, repo_id: str) -> MemoryState:
        """Serialize current graph to a MemoryState for persistence."""
        return MemoryState(
            repo_id=repo_id,
            nodes=tuple(self._nodes.values()),
            edges=tuple(self._edges),
            entries=tuple(self._entries),
            scan_history=tuple(self._scan_history),
        )

    @classmethod
    def from_state(cls, state: MemoryState) -> "PersistentSemanticGraph":
        """Restore a graph from a persisted MemoryState."""
        graph = cls()
        for node in state.nodes:
            graph._nodes[node.node_id] = node
        graph._edges.extend(state.edges)
        graph._entries.extend(state.entries)
        graph._scan_history.extend(state.scan_history)
        # Rebuild adjacency indexes from edges
        for edge in state.edges:
            graph._edges_by_source.setdefault(edge.source_node_id, []).append(edge)
            graph._edges_by_target.setdefault(edge.target_node_id, []).append(edge)
        return graph
