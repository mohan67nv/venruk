"""
GA-7B KnowledgeReuseEngine — deterministic knowledge reuse detection.

This engine is the architectural foundation for AI Code Churn Prevention.

Principle: Before an AI assistant or engineer creates new code for a
capability, the platform should answer: "Does this repository already
have this capability?"

No external dependencies. No LLMs. No embeddings.
All reuse detection is based on:
  1. Capability tag matching (exact and prefix)
  2. Name token similarity (Jaccard on normalized tokens)
  3. Persistent pattern detection (patterns seen in multiple scans)

ReuseCandidate
--------------
Each ReuseCandidate represents an existing entity that satisfies (or
partially satisfies) a query for a new capability.

Fields:
  node_id:          canonical node in RepositoryMemory
  entity_name:      human-readable name
  capability_tags:  matched capability tags
  match_score:      0.0-1.0 relevance score
  match_type:       "exact", "partial", "structural"
  evidence:         human-readable explanation of the match
  confidence:       confidence in the recommendation (0.0-1.0)
  recommendation:   actionable guidance for the engineer

Query processing
----------------
1. Tokenize query string into name tokens
2. Search capability index for tags containing query tokens
3. Search all nodes by name token Jaccard
4. Rank by combined score
5. Return top N results with evidence

Competitive Advantage Review
-----------------------------
This engine directly reduces AI Code Churn:
  "If the AI Copilot checks RepositoryMemory before suggesting new JWT
  authentication code and finds AuthService, it saves 2-4 hours of
  engineering effort and prevents a duplication vulnerability."

The accumulated reuse intelligence grows more valuable over time:
each scan adds more capability observations, making future reuse
detection more accurate. This is the compound-interest effect of
institutional memory.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.memory.index import SemanticIndex
    from venruk.intelligence.memory.models import MemoryNode

_SPLIT_RE = re.compile(r"[_\-\.\s]+|(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def _tokenize(text: str) -> frozenset[str]:
    tokens = _SPLIT_RE.sub("_", text).lower().split("_")
    return frozenset(t for t in tokens if len(t) > 1)


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


# ── Output model ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ReuseCandidate:
    """
    An existing entity that satisfies (or partially satisfies) a reuse query.

    Fields
    ------
    node_id:          canonical_id of the MemoryNode in RepositoryMemory.
    entity_name:      human-readable name of the existing entity.
    entity_type:      entity type string.
    capability_tags:  matched capability tags on this entity.
    match_score:      0.0-1.0 relevance score.
    match_type:       "exact"     — capability tag matches exactly
                      "partial"   — some tokens match
                      "structural" — structural feature overlap
    evidence:         human-readable list of match reasons.
    confidence:       confidence in the recommendation (0.0-1.0).
    recommendation:   actionable guidance (e.g., "Reuse existing AuthService").
    scan_count:       how many scans this entity has appeared in (persistence signal).
    """
    node_id: str
    entity_name: str
    entity_type: str
    capability_tags: tuple[str, ...]
    match_score: float
    match_type: str
    evidence: tuple[str, ...]
    confidence: float
    recommendation: str
    scan_count: int = 1

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.7

    @property
    def is_persistent(self) -> bool:
        """True when the entity was seen across multiple scans."""
        return self.scan_count > 1


# ── Engine ─────────────────────────────────────────────────────────────────────

class KnowledgeReuseEngine:
    """
    Deterministic knowledge reuse detection engine.

    Answers the question: "Does this repository already have this capability?"

    Usage
    -----
    ::

        engine = KnowledgeReuseEngine()
        candidates = engine.knowledge_reuse("jwt authentication", index, top_n=5)
        for c in candidates:
            print(c.recommendation)
    """

    REUSE_VERSION: str = "reuse/1.0"

    def knowledge_reuse(
        self,
        query: str,
        index: "SemanticIndex",
        top_n: int = 10,
        min_score: float = 0.15,
    ) -> tuple[ReuseCandidate, ...]:
        """
        Search RepositoryMemory for existing entities matching a capability query.

        Parameters
        ----------
        query:     natural-language or keyword query for a capability.
                   Examples: "jwt authentication", "retry logic", "feature flags"
        index:     live SemanticIndex from RepositoryMemory.
        top_n:     maximum results to return.
        min_score: minimum relevance score (0.0-1.0) to include.

        Returns
        -------
        tuple[ReuseCandidate, ...] ordered by match_score descending.

        Time: O(N) over all indexed nodes.
        """
        query_tokens = _tokenize(query)
        query_caps = frozenset(query.lower().split())

        candidates: list[tuple[float, ReuseCandidate]] = []

        for node in index.all_nodes():
            result = self._score_node(node, query_tokens, query_caps, query)
            if result is not None and result[0] >= min_score:
                candidates.append(result)

        candidates.sort(key=lambda x: x[0], reverse=True)
        return tuple(c for _, c in candidates[:top_n])

    def _score_node(
        self,
        node: "MemoryNode",
        query_tokens: frozenset[str],
        query_caps: frozenset[str],
        original_query: str,
    ) -> tuple[float, ReuseCandidate] | None:
        """Score a single node against the query. Returns None if no match."""
        evidence: list[str] = []
        scores: list[float] = []
        match_type = "structural"

        # Score 1: capability tag exact match
        node_cap_tokens = frozenset(
            tag.lower() for tag in node.capability_tags
            if not tag.lower().startswith(("owner:", "arch:", "decision:"))
        )
        cap_jaccard = _jaccard(query_caps, node_cap_tokens)
        if cap_jaccard >= 0.5:
            match_type = "exact"
            evidence.append(
                f"Capability tags match query: {', '.join(query_caps & node_cap_tokens)}"
            )
        elif cap_jaccard >= 0.2:
            match_type = "partial"
            evidence.append(f"Partial capability tag overlap ({cap_jaccard:.0%}).")
        scores.append(cap_jaccard * 0.5)

        # Score 2: name token Jaccard
        name_tokens = _tokenize(node.entity_name)
        name_j = _jaccard(query_tokens, name_tokens)
        if name_j >= 0.4:
            if match_type == "structural":
                match_type = "partial"
            evidence.append(
                f"Name '{node.entity_name}' matches query tokens: "
                f"{', '.join(query_tokens & name_tokens)}."
            )
        scores.append(name_j * 0.4)

        # Score 3: tag overlap
        tag_tokens = _tokenize(" ".join(node.tags))
        tag_j = _jaccard(query_tokens, tag_tokens)
        scores.append(tag_j * 0.1)

        total_score = sum(scores)
        if total_score < 0.05:
            return None

        confidence = min(1.0, total_score * (1.0 + 0.1 * node.scan_count))
        recommendation = self._make_recommendation(node, match_type, original_query)

        candidate = ReuseCandidate(
            node_id=node.node_id,
            entity_name=node.entity_name,
            entity_type=node.entity_type,
            capability_tags=node.capability_tags,
            match_score=round(total_score, 4),
            match_type=match_type,
            evidence=tuple(evidence) if evidence else ("Structural feature overlap.",),
            confidence=round(confidence, 4),
            recommendation=recommendation,
            scan_count=node.scan_count,
        )
        return total_score, candidate

    @staticmethod
    def _make_recommendation(
        node: "MemoryNode", match_type: str, query: str
    ) -> str:
        if match_type == "exact":
            return (
                f"Reuse existing '{node.entity_name}' ({node.entity_type}). "
                f"This component already provides the '{query}' capability."
            )
        elif match_type == "partial":
            return (
                f"Consider extending '{node.entity_name}' ({node.entity_type}) "
                f"instead of creating new code for '{query}'."
            )
        else:
            return (
                f"'{node.entity_name}' ({node.entity_type}) has structural similarities "
                f"to '{query}' — review before creating new code."
            )
