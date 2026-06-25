"""
GA-7B SemanticIndex — deterministic, storage-independent indexes.

Indexes are built over the live PersistentSemanticGraph and updated
incrementally as nodes/edges are added.  They are storage-independent:
no filesystem I/O; no network; pure in-memory dict structures.

Index taxonomy
--------------
EntityIndex:        node_id → MemoryNode              (primary lookup)
LogicalIndex:       logical_id → MemoryNode           (cross-scan lookup)
SemanticIndex_:     semantic_id → [MemoryNode]        (similarity lookup)
TypeIndex:          entity_type → [MemoryNode]        (type-based lookup)
OwnerIndex:         owner_name → [MemoryNode]         (ownership lookup)
CapabilityIndex:    capability_tag → [MemoryNode]     (capability lookup)
PatternIndex:       pattern_type → [MemoryNode]       (pattern lookup)
ArchitectureIndex:  arch_style → [MemoryNode]         (architecture lookup)
ScanIndex:          scan_id → [MemoryNode]            (scan-based lookup)
DecisionIndex:      decision_type → [MemoryNode]      (decision lookup)

Performance
-----------
add_node(): O(T) where T = number of capability/tag fields (small constant).
lookup:     O(1) dict access, O(k) iteration over result set.
All indexes share MemoryNode references — no duplication.

Trust Review
------------
Indexes are derived from MemoryNode objects which carry full provenance.
No information is added or transformed in the index — only reorganised.
"""
from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.memory.models import MemoryNode


class SemanticIndex:
    """
    Deterministic multi-dimensional index over RepositoryMemory nodes.

    Provides O(1) or O(k) lookups across all key dimensions.
    Updated incrementally: add_node() is called once per node write.

    Indexes maintained:
      entity_index        node_id → MemoryNode
      logical_index       logical_id → MemoryNode
      type_index          entity_type → [MemoryNode]
      owner_index         owner_tag → [MemoryNode]
      capability_index    capability_tag → [MemoryNode]
      pattern_index       pattern tag → [MemoryNode]
      architecture_index  architecture tag → [MemoryNode]
      scan_index          scan_id → [MemoryNode]
      decision_index      decision_type tag → [MemoryNode]
    """

    def __init__(self) -> None:
        # Primary indexes
        self.entity_index: dict[str, "MemoryNode"] = {}
        self.logical_index: dict[str, "MemoryNode"] = {}
        # Multi-value indexes
        self.type_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.owner_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.capability_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.pattern_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.architecture_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.scan_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        self.decision_index: dict[str, list["MemoryNode"]] = defaultdict(list)
        # Semantic (semantic_id) — one-to-many (multiple entities can share a semantic_id)
        self.semantic_index: dict[str, list["MemoryNode"]] = defaultdict(list)

    def add_node(self, node: "MemoryNode") -> None:
        """
        Update all indexes for a new or updated MemoryNode.

        Called once per graph.add_node() operation.
        O(T) where T = number of tag/capability fields (small constant).
        """
        node_id = node.node_id

        # Primary
        self.entity_index[node_id] = node
        self.logical_index[node.identity.logical_id] = node

        # Type
        if node_id not in {n.node_id for n in self.type_index[node.entity_type]}:
            self.type_index[node.entity_type].append(node)
        else:
            self.type_index[node.entity_type] = [
                node if n.node_id == node_id else n
                for n in self.type_index[node.entity_type]
            ]

        # Semantic
        sid = node.identity.semantic_id
        existing = [n for n in self.semantic_index[sid] if n.node_id != node_id]
        self.semantic_index[sid] = existing + [node]

        # Scan
        scan_id = node.last_seen_scan
        if scan_id and node_id not in {n.node_id for n in self.scan_index[scan_id]}:
            self.scan_index[scan_id].append(node)

        # Capability tags — route to sub-indexes by prefix
        for tag in node.capability_tags:
            lower = tag.lower()
            if lower.startswith("owner:"):
                owner = tag[6:]
                self._add_to_list(self.owner_index, owner, node)
            elif lower.startswith("pattern:"):
                pattern = tag[8:]
                self._add_to_list(self.pattern_index, pattern, node)
            elif lower.startswith("arch:"):
                arch = tag[5:]
                self._add_to_list(self.architecture_index, arch, node)
            elif lower.startswith("decision:"):
                dtype = tag[9:]
                self._add_to_list(self.decision_index, dtype, node)
            else:
                self._add_to_list(self.capability_index, tag, node)

        # Tags
        for tag in node.tags:
            self._add_to_list(self.capability_index, tag, node)

    @staticmethod
    def _add_to_list(
        index: dict[str, list["MemoryNode"]], key: str, node: "MemoryNode"
    ) -> None:
        lst = index[key]
        if node.node_id not in {n.node_id for n in lst}:
            lst.append(node)
        else:
            index[key] = [node if n.node_id == node.node_id else n for n in lst]

    # ── Lookup API ────────────────────────────────────────────────────────────

    def by_id(self, node_id: str) -> "MemoryNode | None":
        return self.entity_index.get(node_id)

    def by_logical_id(self, logical_id: str) -> "MemoryNode | None":
        return self.logical_index.get(logical_id)

    def by_type(self, entity_type: str) -> tuple["MemoryNode", ...]:
        return tuple(self.type_index.get(entity_type, []))

    def by_owner(self, owner: str) -> tuple["MemoryNode", ...]:
        return tuple(self.owner_index.get(owner, []))

    def by_capability(self, capability: str) -> tuple["MemoryNode", ...]:
        return tuple(self.capability_index.get(capability, []))

    def by_pattern(self, pattern: str) -> tuple["MemoryNode", ...]:
        return tuple(self.pattern_index.get(pattern, []))

    def by_architecture(self, arch: str) -> tuple["MemoryNode", ...]:
        return tuple(self.architecture_index.get(arch, []))

    def by_scan(self, scan_id: str) -> tuple["MemoryNode", ...]:
        return tuple(self.scan_index.get(scan_id, []))

    def by_semantic_id(self, semantic_id: str) -> tuple["MemoryNode", ...]:
        return tuple(self.semantic_index.get(semantic_id, []))

    def all_nodes(self) -> tuple["MemoryNode", ...]:
        return tuple(self.entity_index.values())

    def all_capability_tags(self) -> tuple[str, ...]:
        return tuple(sorted(self.capability_index.keys()))

    def all_owners(self) -> tuple[str, ...]:
        return tuple(sorted(self.owner_index.keys()))

    def all_patterns(self) -> tuple[str, ...]:
        return tuple(sorted(self.pattern_index.keys()))

    def all_architectures(self) -> tuple[str, ...]:
        return tuple(sorted(self.architecture_index.keys()))

    @property
    def node_count(self) -> int:
        return len(self.entity_index)
