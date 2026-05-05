"""
GA-7C CapabilityCatalog — searchable, queryable capability store.

The CapabilityCatalog is the central registry of first-class
RepositoryCapability objects. It provides CRUD operations, multi-dimensional
search, and relationship tracking.

Architecture
------------
Capabilities are indexed by:
  - capability_id (primary key)
  - category (authentication, caching, messaging, etc.)
  - status (active, deprecated, removed)
  - name (normalized for fuzzy matching)
  - tags (multi-value index)
  - providers / consumers (entity ID indices)

All methods return immutable views (tuples).

Performance
-----------
add(): O(1) + O(T) where T = tag count.
find(): O(1) dict lookup.
search(): O(N) linear scan with ranking.
list_*(): O(k) where k = matched count.

Trust Review
------------
Catalog is derived entirely from RepositoryCapability objects which
carry full provenance. The catalog adds no new information — only
indexes for efficient access.
"""
from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from venruk.intelligence.capabilities.capability_models import (
    CapabilityStatus,
    RepositoryCapability,
)
from venruk.intelligence.memory.similarity import _jaccard, _tokenize

if TYPE_CHECKING:
    pass


class CapabilityCatalog:
    """
    Central registry and search interface for RepositoryCapability objects.

    Usage
    -----
    ::

        catalog = CapabilityCatalog()
        catalog.add(capability)
        cap = catalog.find(capability_id)
        auth_caps = catalog.list_by_category("authentication")
    """

    def __init__(self) -> None:
        self._by_id: dict[str, RepositoryCapability] = {}
        self._by_category: dict[str, list[RepositoryCapability]] = defaultdict(list)
        self._by_status: dict[str, list[RepositoryCapability]] = defaultdict(list)
        self._by_tag: dict[str, list[RepositoryCapability]] = defaultdict(list)
        self._by_provider: dict[str, list[RepositoryCapability]] = defaultdict(list)
        self._by_consumer: dict[str, list[RepositoryCapability]] = defaultdict(list)
        # Ordered list for stable iteration
        self._all: list[RepositoryCapability] = []

    # ── Write ──────────────────────────────────────────────────────────────────

    def add(self, capability: RepositoryCapability) -> None:
        """
        Register a capability. If already present, replaces with the new version.

        O(1) + O(T) where T = tag count.
        """
        cid = capability.capability_id
        self._by_id[cid] = capability
        self._by_category[capability.identity.category].append(capability)
        self._by_status[capability.status.value].append(capability)
        for tag in capability.tags:
            self._by_tag[tag].append(capability)
        for provider in capability.providers:
            self._by_provider[provider].append(capability)
        for consumer in capability.consumers:
            self._by_consumer[consumer].append(capability)
        # Replace if already exists
        for i, c in enumerate(self._all):
            if c.capability_id == cid:
                self._all[i] = capability
                return
        self._all.append(capability)

    def add_all(self, capabilities: tuple[RepositoryCapability, ...]) -> None:
        """Register multiple capabilities. O(N*T)."""
        for cap in capabilities:
            self.add(cap)

    # ── Read ───────────────────────────────────────────────────────────────────

    def find(self, capability_id: str) -> RepositoryCapability | None:
        """O(1) lookup by primary key."""
        return self._by_id.get(capability_id)

    def get(self, capability_id: str) -> RepositoryCapability:
        """Like find() but raises KeyError if not found."""
        if capability_id not in self._by_id:
            raise KeyError(f"Capability not found: {capability_id}")
        return self._by_id[capability_id]

    def list_capabilities(self) -> tuple[RepositoryCapability, ...]:
        """All capabilities in insertion order."""
        return tuple(self._all)

    def list_active(self) -> tuple[RepositoryCapability, ...]:
        return tuple(c for c in self._all if c.is_active)

    def list_deprecated(self) -> tuple[RepositoryCapability, ...]:
        return tuple(c for c in self._all if c.is_deprecated)

    def list_by_category(self, category: str) -> tuple[RepositoryCapability, ...]:
        return tuple(self._by_category.get(category, []))

    def list_by_status(self, status: str) -> tuple[RepositoryCapability, ...]:
        return tuple(self._by_status.get(status, []))

    def list_by_tag(self, tag: str) -> tuple[RepositoryCapability, ...]:
        return tuple(self._by_tag.get(tag, []))

    def list_by_provider(self, entity_id: str) -> tuple[RepositoryCapability, ...]:
        return tuple(self._by_provider.get(entity_id, []))

    def has(self, capability_id: str) -> bool:
        return capability_id in self._by_id

    @property
    def count(self) -> int:
        return len(self._all)

    @property
    def active_count(self) -> int:
        return sum(1 for c in self._all if c.is_active)

    @property
    def deprecated_count(self) -> int:
        return sum(1 for c in self._all if c.is_deprecated)

    # ── Query ──────────────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_n: int = 20,
        min_score: float = 0.1,
        category_filter: str | None = None,
        status_filter: str | None = None,
    ) -> tuple[RepositoryCapability, ...]:
        """
        Search capabilities by name, description, tags, and category.

        Scoring: weighted combination of:
          - exact category match (w=0.20)
          - name token Jaccard (w=0.40)
          - description token Jaccard (w=0.20)
          - tag token Jaccard (w=0.20)

        Results ordered by score descending, filtered by category/status.

        O(N) where N = total capability count.
        """
        query_tokens = _tokenize(query)
        scored: list[tuple[float, RepositoryCapability]] = []

        candidates = self._all
        if category_filter:
            candidates = [c for c in candidates if c.identity.category == category_filter]
        if status_filter:
            candidates = [c for c in candidates if c.status.value == status_filter]

        for cap in candidates:
            score = self._query_score(cap, query_tokens, query)
            if score >= min_score:
                scored.append((score, cap))

        scored.sort(key=lambda x: x[0], reverse=True)
        return tuple(c for _, c in scored[:top_n])

    def _query_score(
        self,
        cap: RepositoryCapability,
        query_tokens: frozenset[str],
        query: str,
    ) -> float:
        score = 0.0

        # Exact category match
        if query.lower() == cap.identity.category.lower():
            score += 0.20

        # Name token Jaccard
        name_tokens = _tokenize(cap.identity.canonical_name)
        name_j = _jaccard(query_tokens, name_tokens)
        score += name_j * 0.40

        # Description token Jaccard
        desc_tokens = _tokenize(cap.description)
        if desc_tokens:
            score += _jaccard(query_tokens, desc_tokens) * 0.20

        # Tag token Jaccard
        tag_str = " ".join(cap.tags)
        tag_tokens = _tokenize(tag_str)
        if tag_tokens:
            score += _jaccard(query_tokens, tag_tokens) * 0.20

        return round(score, 4)

    # ── Relationship queries ───────────────────────────────────────────────────

    def owners_of(self, capability_id: str) -> tuple[str, ...]:
        cap = self.find(capability_id)
        return cap.owners if cap else ()

    def consumers_of(self, capability_id: str) -> tuple[str, ...]:
        cap = self.find(capability_id)
        return cap.consumers if cap else ()

    def providers_of(self, capability_id: str) -> tuple[str, ...]:
        cap = self.find(capability_id)
        return cap.providers if cap else ()

    def dependencies_of(self, capability_id: str) -> tuple[RepositoryCapability, ...]:
        cap = self.find(capability_id)
        if not cap:
            return ()
        return tuple(
            c for dep_id in cap.dependency_ids
            if (c := self.find(dep_id)) is not None
        )

    def related_capabilities(self, capability_id: str) -> tuple[RepositoryCapability, ...]:
        cap = self.find(capability_id)
        if not cap:
            return ()
        return tuple(
            c for rel_id in cap.related_capability_ids
            if (c := self.find(rel_id)) is not None
        )

    def similar_capabilities(
        self,
        capability_id: str,
        top_n: int = 10,
        min_score: float = 0.3,
    ) -> tuple[RepositoryCapability, ...]:
        """
        Find capabilities similar to the given one by category + name.

        O(N) over all capabilities.
        """
        source = self.find(capability_id)
        if not source:
            return ()

        source_name_tokens = _tokenize(source.identity.canonical_name)
        results: list[tuple[float, RepositoryCapability]] = []

        for cap in self._all:
            if cap.capability_id == capability_id:
                continue

            score = 0.0
            if cap.identity.category == source.identity.category:
                score += 0.50
            cap_name_tokens = _tokenize(cap.identity.canonical_name)
            score += _jaccard(source_name_tokens, cap_name_tokens) * 0.30
            src_tag_set = set(source.tags)
            cap_tag_set = set(cap.tags)
            if src_tag_set and cap_tag_set:
                score += _jaccard(
                    frozenset(src_tag_set), frozenset(cap_tag_set)
                ) * 0.20

            if score >= min_score:
                results.append((score, cap))

        results.sort(key=lambda x: x[0], reverse=True)
        return tuple(c for _, c in results[:top_n])

    def capability_history(self, capability_id: str) -> tuple[RepositoryCapability, ...]:
        """
        Placeholder for capability history (full timeline).
        Returns a singleton tuple containing the current version for now.
        Future: full append-only history of the capability across scans.
        """
        cap = self.find(capability_id)
        return (cap,) if cap else ()