"""
GA-7E EvidenceGraph — immutable evidence chain graph.

An EvidenceGraph is a frozen, append-only DAG linking every engineering
conclusion back to its root evidence sources. It enables Fortune 500
auditors to traverse the complete chain:

  Finding → Pattern → Knowledge Observation → Decision → Correlation → Recommendation

Every node in the graph is an EvidenceGraphNode — a reference to one
engineering object with its explainability metadata.

Design
------
Nodes are added one at a time. Edges are derived from object relationships:
  - decision_ids on a correlation → edge from Correlation to Decision
  - affected_entity_ids → edge from Decision/Correlation to Entity
  - pattern references → edge from observation to pattern
  - recommendation.capability_id → edge from Rec to Capability

The graph is immutable once built. snapshot() returns an EvidenceGraphSnapshot.

Performance
-----------
add_node(): O(1) dict insertion.
add_edge(): O(1) list append.
traverse(object_id): BFS/DFS O(N+E).
snapshot(): O(N+E) to freeze.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.intelligence.explainability.explainability_models import EXPLAINABILITY_VERSION


@dataclass(frozen=True)
class EvidenceGraphNode:
    """
    A single node in the evidence graph.

    Each node represents one engineering object (decision, finding,
    entity, pattern, recommendation, etc.) with its explainability
    context.

    Fields
    ------
    node_id:            the object's ID (decision_id, capability_id, etc.).
    node_type:          "finding", "entity", "pattern", "recommendation",
                        "decision", "correlation", "initiative", "capability".
    label:              human-readable label.
    confidence:         0.0-1.0 confidence at this node.
    evidence:           evidence strings at this node.
    produced_by:        which engine produced this object.
    metadata:           extra context.
    """
    node_id: str
    node_type: str
    label: str = ""
    confidence: float = 0.0
    evidence: tuple[str, ...] = ()
    produced_by: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EvidenceGraphEdge:
    """
    A directed edge connecting two evidence nodes.

    Edges represent "derived from" or "supported by" relationships.

    Fields
    ------
    source_id:   object_id of the source node.
    target_id:   object_id of the target node.
    relationship: "derived_from", "supported_by", "references",
                  "affects", "produces".
    """
    source_id: str
    target_id: str
    relationship: str = "derived_from"


class EvidenceGraphSnapshot:
    """Immutable point-in-time snapshot of an EvidenceGraph."""

    def __init__(
        self,
        nodes: tuple[EvidenceGraphNode, ...],
        edges: tuple[EvidenceGraphEdge, ...],
        snapshot_at: datetime,
    ) -> None:
        self._nodes = nodes
        self._edges = edges
        self._snapshot_at = snapshot_at
        self._node_index: dict[str, EvidenceGraphNode] = {n.node_id: n for n in nodes}
        self._outgoing: dict[str, list[EvidenceGraphEdge]] = {}
        for e in edges:
            self._outgoing.setdefault(e.source_id, []).append(e)

    @property
    def nodes(self) -> tuple[EvidenceGraphNode, ...]:
        return self._nodes

    @property
    def edges(self) -> tuple[EvidenceGraphEdge, ...]:
        return self._edges

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    def node(self, node_id: str) -> EvidenceGraphNode | None:
        return self._node_index.get(node_id)

    def children(self, node_id: str) -> tuple[EvidenceGraphEdge, ...]:
        return tuple(self._outgoing.get(node_id, []))

    def traverse(self, node_id: str, max_depth: int = 10) -> list[str]:
        """BFS traversal from node_id outward. Returns ordered node_ids."""
        visited: set[str] = set()
        queue: list[tuple[str, int]] = [(node_id, 0)]
        result: list[str] = []
        while queue:
            current, depth = queue.pop(0)
            if current in visited or depth > max_depth:
                continue
            visited.add(current)
            result.append(current)
            for edge in self._outgoing.get(current, []):
                if edge.target_id not in visited:
                    queue.append((edge.target_id, depth + 1))
        return result


class EvidenceGraph:
    """
    Append-only, immutable evidence DAG.

    Build the graph by adding nodes (one per engineering object) then
    adding edges to represent relationships. Call snapshot() to freeze.

    Usage
    -----
    ::

        graph = EvidenceGraph()
        graph.add_node(EvidenceGraphNode("d1", "decision", "Auth consolidation"))
        graph.add_node(EvidenceGraphNode("f1", "finding", "JWT vulnerability"))
        graph.add_edge("d1", "f1", "derived_from")
        snap = graph.snapshot()
        snap.node("d1")     # EvidenceGraphNode
        snap.traverse("d1") # ["d1", "f1"]
    """

    def __init__(self) -> None:
        self._nodes: dict[str, EvidenceGraphNode] = {}
        self._edges: list[EvidenceGraphEdge] = []

    def add_node(self, node: EvidenceGraphNode) -> None:
        self._nodes[node.node_id] = node

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        relationship: str = "derived_from",
    ) -> None:
        self._edges.append(EvidenceGraphEdge(source_id, target_id, relationship))

    def node(self, node_id: str) -> EvidenceGraphNode | None:
        return self._nodes.get(node_id)

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    def snapshot(self) -> EvidenceGraphSnapshot:
        from datetime import UTC, datetime as dt
        return EvidenceGraphSnapshot(
            nodes=tuple(self._nodes.values()),
            edges=tuple(self._edges),
            snapshot_at=dt.now(UTC),
        )