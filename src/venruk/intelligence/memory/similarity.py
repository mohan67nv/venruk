"""
GA-7B SimilarityEngine — deterministic entity similarity.

No embeddings. No vector databases. No LLMs. No external dependencies.

Similarity is computed entirely from structured engineering intelligence:
entity names, types, capability tags, ownership, and patterns.

This is architecturally correct because:
1. Structural similarity is auditable — every score is explainable.
2. Structural similarity is deterministic — same inputs → same score.
3. Structural similarity scales — O(N*M) at most, O(N) typical.
4. Vector-based similarity can be layered ON TOP of structural similarity
   in a future GA-9 layer without changing this foundation.

Similarity algorithm
--------------------
For two entities A and B, similarity score S(A,B) is:

  S = w1 * type_match
    + w2 * name_token_jaccard
    + w3 * capability_jaccard
    + w4 * owner_jaccard
    + w5 * pattern_jaccard

  Where:
    type_match           = 1.0 if entity_type matches, else 0.0
    name_token_jaccard   = |tokens(A) ∩ tokens(B)| / |tokens(A) ∪ tokens(B)|
    capability_jaccard   = |caps(A) ∩ caps(B)| / |caps(A) ∪ caps(B)|
    owner_jaccard        = |owners(A) ∩ owners(B)| / |owners(A) ∪ owners(B)|
    pattern_jaccard      = |patterns(A) ∩ patterns(B)| / |patterns(A) ∪ patterns(B)|

  Weights (sum = 1.0):
    w1 = 0.30   type match (strong signal: comparing apples to oranges is meaningless)
    w2 = 0.30   name tokens (most readable signal)
    w3 = 0.25   capability overlap (behavioral similarity)
    w4 = 0.10   owner overlap (organizational similarity)
    w5 = 0.05   pattern overlap (structural similarity)

Confidence
----------
confidence = min(1.0, score * consistency_factor)
consistency_factor increases with more evidence dimensions:
  all 5 dimensions populated → 1.0
  4 dimensions → 0.9
  3 dimensions → 0.8
  etc.

Trust Review
------------
Every SimilarityResult carries:
  - the exact score breakdown (per-dimension scores)
  - the evidence list (what drove the score)
  - the explanation (human-readable narrative)
  - both entity IDs for audit tracing
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.memory.models import MemoryNode

# Weight vector (must sum to 1.0)
_W_TYPE = 0.30
_W_NAME = 0.30
_W_CAPABILITY = 0.25
_W_OWNER = 0.10
_W_PATTERN = 0.05

_SPLIT_RE = re.compile(r"[_\-\.\s]+|(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def _tokenize(name: str) -> frozenset[str]:
    """Split name into lowercase tokens for Jaccard comparison."""
    tokens = _SPLIT_RE.sub("_", name).lower().split("_")
    return frozenset(t for t in tokens if len(t) > 1)


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    """Jaccard similarity: |A ∩ B| / |A ∪ B|. Returns 0.0 when both empty."""
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def _extract_owners(node: "MemoryNode") -> frozenset[str]:
    return frozenset(
        tag[6:] for tag in node.capability_tags if tag.lower().startswith("owner:")
    )


def _extract_patterns(node: "MemoryNode") -> frozenset[str]:
    return frozenset(
        tag[8:] for tag in node.capability_tags if tag.lower().startswith("pattern:")
    )


def _extract_capabilities(node: "MemoryNode") -> frozenset[str]:
    return frozenset(
        tag for tag in node.capability_tags
        if not tag.lower().startswith(("owner:", "pattern:", "arch:", "decision:"))
    )


# ── Output models ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SimilarityScore:
    """Per-dimension breakdown of a similarity score."""
    type_score: float = 0.0
    name_score: float = 0.0
    capability_score: float = 0.0
    owner_score: float = 0.0
    pattern_score: float = 0.0
    weighted_total: float = 0.0
    dimensions_used: int = 0


@dataclass(frozen=True)
class SimilarityResult:
    """
    Deterministic, explainable similarity result for two MemoryNodes.

    Fields
    ------
    source_node_id:     node_id of the query entity.
    similar_node_id:    node_id of the similar entity.
    source_name:        name of the query entity.
    similar_name:       name of the similar entity.
    score:              overall similarity score 0.0-1.0.
    confidence:         confidence in the score 0.0-1.0.
    breakdown:          per-dimension SimilarityScore.
    evidence:           list of human-readable evidence strings.
    explanation:        narrative summary of why they are similar.
    """
    source_node_id: str
    similar_node_id: str
    source_name: str
    similar_name: str
    score: float
    confidence: float
    breakdown: SimilarityScore
    evidence: tuple[str, ...] = ()
    explanation: str = ""

    @property
    def is_strong(self) -> bool:
        return self.score >= 0.7

    @property
    def is_moderate(self) -> bool:
        return 0.4 <= self.score < 0.7

    @property
    def is_weak(self) -> bool:
        return self.score < 0.4


# ── Engine ─────────────────────────────────────────────────────────────────────

class SimilarityEngine:
    """
    Deterministic structural similarity engine.

    No ML. No embeddings. No external dependencies.
    All similarity computed from structured engineering intelligence.

    Usage
    -----
    ::

        engine = SimilarityEngine()
        results = engine.similar_entities(query_node, candidate_nodes, top_n=5)
        pairs = engine.similar_capabilities(cap_tag, all_nodes, top_n=10)
    """

    SIMILARITY_VERSION: str = "similarity/1.0"

    def similar_entities(
        self,
        query: "MemoryNode",
        candidates: tuple["MemoryNode", ...],
        top_n: int = 10,
        min_score: float = 0.2,
    ) -> tuple[SimilarityResult, ...]:
        """
        Find the most similar MemoryNodes to `query` among `candidates`.

        Excludes self-comparison.  Returns at most `top_n` results with
        score >= `min_score`, ordered by score descending.

        Time: O(C) where C = len(candidates).
        """
        results: list[SimilarityResult] = []
        for candidate in candidates:
            if candidate.node_id == query.node_id:
                continue
            result = self._compute_similarity(query, candidate)
            if result.score >= min_score:
                results.append(result)
        results.sort(key=lambda r: r.score, reverse=True)
        return tuple(results[:top_n])

    def similar_capabilities(
        self,
        capability_tag: str,
        nodes: tuple["MemoryNode", ...],
        top_n: int = 10,
    ) -> tuple["MemoryNode", ...]:
        """
        Return nodes that share the given capability_tag.
        O(N). Returns up to top_n nodes ordered by confidence.
        """
        matching = [
            n for n in nodes
            if capability_tag in n.capability_tags
        ]
        matching.sort(key=lambda n: n.confidence, reverse=True)
        return tuple(matching[:top_n])

    def _compute_similarity(
        self, a: "MemoryNode", b: "MemoryNode"
    ) -> SimilarityResult:
        evidence: list[str] = []

        # Dimension 1: entity type match
        type_score = 1.0 if a.entity_type == b.entity_type else 0.0
        if type_score:
            evidence.append(f"Both are {a.entity_type} entities.")

        # Dimension 2: name token Jaccard
        tok_a = _tokenize(a.entity_name)
        tok_b = _tokenize(b.entity_name)
        name_score = _jaccard(tok_a, tok_b)
        if name_score > 0.3:
            shared = tok_a & tok_b
            evidence.append(f"Shared name tokens: {', '.join(sorted(shared))}.")

        # Dimension 3: capability Jaccard
        cap_a = _extract_capabilities(a)
        cap_b = _extract_capabilities(b)
        cap_score = _jaccard(cap_a, cap_b)
        if cap_score > 0.2:
            shared_caps = cap_a & cap_b
            evidence.append(f"Shared capabilities: {', '.join(sorted(shared_caps))}.")

        # Dimension 4: owner Jaccard
        own_a = _extract_owners(a)
        own_b = _extract_owners(b)
        owner_score = _jaccard(own_a, own_b)
        if owner_score > 0.2:
            evidence.append(f"Shared owners: {', '.join(sorted(own_a & own_b))}.")

        # Dimension 5: pattern Jaccard
        pat_a = _extract_patterns(a)
        pat_b = _extract_patterns(b)
        pattern_score = _jaccard(pat_a, pat_b)
        if pattern_score > 0.2:
            evidence.append(f"Shared patterns: {', '.join(sorted(pat_a & pat_b))}.")

        # Weighted total
        weighted = (
            _W_TYPE * type_score
            + _W_NAME * name_score
            + _W_CAPABILITY * cap_score
            + _W_OWNER * owner_score
            + _W_PATTERN * pattern_score
        )

        # Confidence: increases with dimensions populated
        dims_used = sum(1 for s in (type_score, name_score, cap_score, owner_score, pattern_score) if s > 0)
        consistency = 0.7 + 0.06 * dims_used
        confidence = min(1.0, round(weighted * consistency, 4))

        breakdown = SimilarityScore(
            type_score=round(type_score, 4),
            name_score=round(name_score, 4),
            capability_score=round(cap_score, 4),
            owner_score=round(owner_score, 4),
            pattern_score=round(pattern_score, 4),
            weighted_total=round(weighted, 4),
            dimensions_used=dims_used,
        )

        explanation = self._explain(a, b, breakdown, evidence)

        return SimilarityResult(
            source_node_id=a.node_id,
            similar_node_id=b.node_id,
            source_name=a.entity_name,
            similar_name=b.entity_name,
            score=round(weighted, 4),
            confidence=confidence,
            breakdown=breakdown,
            evidence=tuple(evidence),
            explanation=explanation,
        )

    @staticmethod
    def _explain(
        a: "MemoryNode",
        b: "MemoryNode",
        bd: SimilarityScore,
        evidence: list[str],
    ) -> str:
        if bd.weighted_total >= 0.7:
            strength = "highly similar"
        elif bd.weighted_total >= 0.4:
            strength = "moderately similar"
        elif bd.weighted_total >= 0.2:
            strength = "weakly similar"
        else:
            strength = "dissimilar"
        return (
            f"'{a.entity_name}' and '{b.entity_name}' are {strength} "
            f"(score: {bd.weighted_total:.2f}). "
            + " ".join(evidence[:2])
        )
