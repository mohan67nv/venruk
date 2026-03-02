"""
KnowledgeGraph — immutable adjacency view over a KnowledgeRegistry.

KnowledgeGraph is built from a finalized KnowledgeRegistry and provides
efficient relationship traversal without re-reading the registry.

Design contracts
----------------
Constructed once from a registry snapshot.
Immutable after construction: no entity or relationship additions.
Adjacency is stored as dict[entity_id, list[KnowledgeRelationship]].
Reverse adjacency is also maintained for O(k) incoming-edge queries.

Performance Review
------------------
from_registry:  O(E + R) where E = entities, R = relationships.
neighbors:      O(k) where k = outgoing edges from that entity.
predecessors:   O(k) incoming edges.
all_paths:      O(V+E) BFS; depth-limited to avoid infinite traversal.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.entity import KnowledgeEntity
    from venruk.intelligence.knowledge.models import KnowledgeRelationshipType
    from venruk.intelligence.knowledge.registry import KnowledgeRegistry
    from venruk.intelligence.knowledge.relationship import KnowledgeRelationship


class KnowledgeGraph:
    """
    Immutable adjacency-list graph over registered entities and relationships.

    Constructed from a KnowledgeRegistry after all capabilities have
    contributed.  Provides O(k) traversal APIs for future reasoning engines.
    """

    _MAX_PATH_DEPTH: int = 20

    def __init__(
        self,
        entities: dict[str, "KnowledgeEntity"],
        adj: dict[str, list["KnowledgeRelationship"]],
        rev_adj: dict[str, list["KnowledgeRelationship"]],
    ) -> None:
        self._entities = entities
        self._adj = adj        # source_id -> [relationships]
        self._rev_adj = rev_adj  # target_id -> [relationships]

    @classmethod
    def from_registry(cls, registry: "KnowledgeRegistry") -> "KnowledgeGraph":
        """
        Build a KnowledgeGraph from a populated registry.  O(E + R).
        """
        entities = {e.entity_id: e for e in registry.all_entities()}
        adj: dict[str, list["KnowledgeRelationship"]] = defaultdict(list)
        rev_adj: dict[str, list["KnowledgeRelationship"]] = defaultdict(list)
        for rel in registry.all_relationships():
            adj[rel.source_id].append(rel)
            rev_adj[rel.target_id].append(rel)
        return cls(
            entities=entities,
            adj=dict(adj),
            rev_adj=dict(rev_adj),
        )

    # ── Entity access ─────────────────────────────────────────────────────────

    def get_entity(self, entity_id: str) -> "KnowledgeEntity | None":
        return self._entities.get(entity_id)

    @property
    def entity_count(self) -> int:
        return len(self._entities)

    @property
    def relationship_count(self) -> int:
        return sum(len(v) for v in self._adj.values())

    # ── Adjacency traversal ───────────────────────────────────────────────────

    def neighbors(
        self,
        entity_id: str,
        rel_type: "KnowledgeRelationshipType | None" = None,
    ) -> list["KnowledgeEntity"]:
        """
        Return all entities directly reachable from entity_id.

        Optionally filter by relationship type.  O(k).
        """
        rels = self._adj.get(entity_id, [])
        if rel_type is not None:
            rels = [r for r in rels if r.relationship_type == rel_type]
        result = []
        for r in rels:
            e = self._entities.get(r.target_id)
            if e is not None:
                result.append(e)
        return result

    def predecessors(
        self,
        entity_id: str,
        rel_type: "KnowledgeRelationshipType | None" = None,
    ) -> list["KnowledgeEntity"]:
        """Return all entities that have an edge pointing to entity_id.  O(k)."""
        rels = self._rev_adj.get(entity_id, [])
        if rel_type is not None:
            rels = [r for r in rels if r.relationship_type == rel_type]
        result = []
        for r in rels:
            e = self._entities.get(r.source_id)
            if e is not None:
                result.append(e)
        return result

    def outgoing_relationships(
        self,
        entity_id: str,
        rel_type: "KnowledgeRelationshipType | None" = None,
    ) -> list["KnowledgeRelationship"]:
        """Return outgoing KnowledgeRelationship objects for entity_id.  O(k)."""
        rels = self._adj.get(entity_id, [])
        if rel_type is not None:
            return [r for r in rels if r.relationship_type == rel_type]
        return list(rels)

    # ── Reachability ──────────────────────────────────────────────────────────

    def reachable_from(
        self,
        entity_id: str,
        max_depth: int | None = None,
    ) -> set[str]:
        """
        BFS reachability from entity_id.  Returns set of reachable entity IDs.
        Depth-limited by _MAX_PATH_DEPTH or max_depth.  O(V + E).
        """
        limit = min(max_depth or self._MAX_PATH_DEPTH, self._MAX_PATH_DEPTH)
        visited: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(entity_id, 0)])
        while queue:
            current, depth = queue.popleft()
            if current in visited or depth > limit:
                continue
            visited.add(current)
            for rel in self._adj.get(current, []):
                if rel.target_id not in visited:
                    queue.append((rel.target_id, depth + 1))
        visited.discard(entity_id)
        return visited

    def shortest_path(
        self, source_id: str, target_id: str
    ) -> list[str] | None:
        """
        BFS shortest path between source and target.
        Returns list of entity IDs (inclusive) or None if unreachable.
        O(V + E).
        """
        if source_id not in self._entities or target_id not in self._entities:
            return None
        parent: dict[str, str | None] = {source_id: None}
        queue: deque[str] = deque([source_id])
        while queue:
            current = queue.popleft()
            if current == target_id:
                path: list[str] = []
                node: str | None = target_id
                while node is not None:
                    path.append(node)
                    node = parent[node]
                return list(reversed(path))
            for rel in self._adj.get(current, []):
                if rel.target_id not in parent:
                    parent[rel.target_id] = current
                    queue.append(rel.target_id)
        return None
