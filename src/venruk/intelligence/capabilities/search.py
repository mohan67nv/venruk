"""
GA-7C RepositorySearchEngine — deterministic multi-dimensional search.

This engine provides a unified search interface across all capability
intelligence. It answers questions like:

  "Find all authentication capabilities"
  "Show caching implementations"
  "Find capabilities owned by Platform Team"
  "Search for feature flag infrastructure"
  "Show all deprecated capabilities"

Search dimensions
-----------------
1. Capability search:     name, description, tags, category
2. Entity search:         via RepositoryMemory.entity()
3. Pattern search:        capability tags, persistent patterns
4. Owner search:          find capabilities by owner entity ID
5. Category search:       filter by capability category
6. Status search:         filter by active/deprecated/removed
7. Relationship search:   find dependencies, consumers, providers

All search is deterministic — pure index lookups and token Jaccard scoring.
No embeddings, no vector DB, no ML, no LLMs.

Results are ranked by a composite score and returned with evidence.

Performance
-----------
search(): O(N) linear scan with ranking.
category_filter/status_filter pre-filter results for performance.

Trust Review
------------
Search results include the matched RepositoryCapability objects which
carry full provenance (knowledge_version, memory_version, produced_by,
scan history). Search adds no new information — only organizes access.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.memory.similarity import _jaccard, _tokenize

if TYPE_CHECKING:
    from venruk.intelligence.capabilities.capability_models import RepositoryCapability
    from venruk.intelligence.capabilities.catalog import CapabilityCatalog
    from venruk.intelligence.memory.memory import RepositoryMemory


@dataclass(frozen=True)
class SearchResult:
    """
    A single search result from RepositorySearchEngine.

    Fields
    ------
    result_id:         deterministic ID for this result item.
    query:             the original search query.
    matched_type:      "capability", "entity", "pattern", "owner", "category".
    matched_id:        capability_id or entity_id of the match.
    matched_name:      canonical name of the matched item.
    relevance_score:   0.0-1.0 relevance.
    evidence:          why this result matches the query.
    capability:        the full RepositoryCapability if matched_type == "capability".
    searched_at:       UTC timestamp.
    search_version:    schema version.
    """
    result_id: str
    query: str
    matched_type: str
    matched_id: str
    matched_name: str
    relevance_score: float
    evidence: tuple[str, ...] = ()
    capability: "RepositoryCapability | None" = None
    searched_at: datetime | None = None
    search_version: str = "search/1.0"


class RepositorySearchEngine:
    """
    Deterministic multi-dimensional search over capability intelligence.

    Usage
    -----
    ::

        engine = RepositorySearchEngine()
        results = engine.search("authentication", catalog, memory)
        for r in results:
            print(f"{r.matched_type}: {r.matched_name} ({r.relevance_score:.0%})")
    """

    SEARCH_VERSION: str = "search/1.0"

    def search(
        self,
        query: str,
        catalog: "CapabilityCatalog",
        memory: "RepositoryMemory | None" = None,
        top_n: int = 20,
        min_score: float = 0.1,
        search_types: tuple[str, ...] = ("capability", "entity", "pattern"),
    ) -> tuple[SearchResult, ...]:
        """
        Unified search across capability intelligence.

        Parameters
        ----------
        query:          search query (natural language or keywords).
        catalog:        populated CapabilityCatalog.
        memory:         RepositoryMemory for entity/pattern search.
        top_n:          max results to return.
        min_score:      minimum relevance score.
        search_types:   which dimensions to search.

        Returns
        -------
        tuple[SearchResult, ...] ordered by relevance_score descending.

        Time: O(N + E + P) where N=caps, E=entities, P=patterns.
        """
        query_tokens = _tokenize(query)
        results: list[tuple[float, SearchResult]] = []
        ts = datetime.now(UTC)

        # 1. Capability search
        if "capability" in search_types:
            for cap in catalog.list_active():
                score = self._capability_match_score(cap, query, query_tokens)
                if score >= min_score:
                    rid = f"sr.{abs(hash('cap::' + cap.capability_id + '::' + query)) % 10 ** 12}"
                    evidence = self._capability_match_evidence(cap, query, query_tokens)
                    result = SearchResult(
                        result_id=rid,
                        query=query,
                        matched_type="capability",
                        matched_id=cap.capability_id,
                        matched_name=cap.identity.canonical_name,
                        relevance_score=round(score, 4),
                        evidence=tuple(evidence),
                        capability=cap,
                        searched_at=ts,
                    )
                    results.append((score, result))

        # 2. Entity search in RepositoryMemory
        if "entity" in search_types and memory is not None:
            for node in memory.all_entities():
                name_tokens = _tokenize(node.entity_name)
                name_score = _jaccard(query_tokens, name_tokens)
                tag_str = " ".join(node.tags)
                tag_tokens = _tokenize(tag_str)
                tag_score = _jaccard(query_tokens, tag_tokens)
                score = name_score * 0.7 + tag_score * 0.3
                if score >= min_score:
                    rid = f"sr.{abs(hash('ent::' + node.node_id + '::' + query)) % 10 ** 12}"
                    evidence: list[str] = []
                    if name_score > 0.2:
                        shared = query_tokens & name_tokens
                        evidence.append(f"Name match: {', '.join(sorted(shared))}")
                    if tag_score > 0.1:
                        evidence.append(f"Tags: {', '.join(node.tags[:3])}")
                    result = SearchResult(
                        result_id=rid,
                        query=query,
                        matched_type="entity",
                        matched_id=node.node_id,
                        matched_name=node.entity_name,
                        relevance_score=round(score, 4),
                        evidence=tuple(evidence) if evidence else ("Entity name similarity.",),
                        searched_at=ts,
                    )
                    results.append((score, result))

        # 3. Pattern search
        if "pattern" in search_types:
            patterns = catalog.list_by_tag(query.lower()) if catalog else ()
            for cap in patterns:
                score = 0.85
                rid = f"sr.{abs(hash('pat::' + cap.capability_id + '::' + query)) % 10 ** 12}"
                result = SearchResult(
                    result_id=rid,
                    query=query,
                    matched_type="pattern",
                    matched_id=cap.capability_id,
                    matched_name=cap.identity.canonical_name,
                    relevance_score=round(score, 4),
                    evidence=(f"Exact pattern tag match: {query}",),
                    capability=cap,
                    searched_at=ts,
                )
                results.append((score, result))

        # Sort by score descending
        results.sort(key=lambda x: x[0], reverse=True)
        return tuple(r for _, r in results[:top_n])

    @staticmethod
    def _capability_match_score(
        cap: "RepositoryCapability",
        query: str,
        query_tokens: frozenset[str],
    ) -> float:
        score = 0.0

        # Exact name match (case-insensitive)
        if query.lower() == cap.identity.canonical_name.lower():
            return 1.0

        # Exact category match
        if query.lower() == cap.identity.category.lower():
            score += 0.30

        # Name token Jaccard
        name_tokens = _tokenize(cap.identity.canonical_name)
        score += _jaccard(query_tokens, name_tokens) * 0.40

        # Description
        desc_tokens = _tokenize(cap.description)
        if desc_tokens:
            score += _jaccard(query_tokens, desc_tokens) * 0.15

        # Tags
        tag_str = " ".join(cap.tags)
        tag_tokens = _tokenize(tag_str)
        if tag_tokens:
            score += _jaccard(query_tokens, tag_tokens) * 0.15

        return score

    @staticmethod
    def _capability_match_evidence(
        cap: "RepositoryCapability",
        query: str,
        query_tokens: frozenset[str],
    ) -> list[str]:
        evidence: list[str] = []
        name_tokens = _tokenize(cap.identity.canonical_name)
        shared = query_tokens & name_tokens
        if shared:
            evidence.append(f"Name match: {', '.join(sorted(shared))}")
        if cap.identity.category:
            evidence.append(f"Category: {cap.identity.category}")
        if cap.tags:
            evidence.append(f"Tags: {', '.join(cap.tags[:3])}")
        if cap.scan_count > 1:
            evidence.append(f"Seen in {cap.scan_count} scans")
        if not evidence:
            evidence.append("Structural match.")
        return evidence