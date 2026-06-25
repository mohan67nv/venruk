"""
GA-7C DuplicateCapabilityDetector — AI Code Churn Prevention.

This is the core engine that prevents duplicate engineering work before
it happens. It answers the question: "Does this repository already have
the capability the developer (human or AI) is about to implement?"

Algorithm
---------
Given a new capability proposal (name + tags):
1. Search the CapabilityCatalog for exact capability tag matches.
2. Compute name similarity (token Jaccard) against all existing capabilities.
3. Compute description similarity.
4. If a capability has high-enough similarity → it's a duplicate candidate.
5. Return a DuplicateReport with confidence, evidence, and recommendation.

Deterministic only. No ML. No embeddings. No LLMs.

DuplicateReport
---------------
Each report contains:
  - duplicate_capability_id: ID of the existing capability
  - proposed_name: what was being proposed
  - existing_name: what already exists
  - similarity_score: 0.0-1.0
  - match_type: "exact", "strong", "partial", "none"
  - evidence: why they are considered duplicates
  - recommendation: what the engineer should do
  - affected_entities: consumer/providers of the existing capability

Competitive Advantage
---------------------
This engine is the architectural foundation for AI Code Churn Prevention.
When integrated with AI Copilot (GA-7E), the copilot queries this before
generating any new code. Over time, the accumulated repository memory
makes duplicate detection more accurate — the compound-interest effect
of institutional memory.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from venruk.intelligence.memory.similarity import _jaccard, _tokenize

if TYPE_CHECKING:
    from venruk.intelligence.capabilities.capability_models import RepositoryCapability
    from venruk.intelligence.capabilities.catalog import CapabilityCatalog


@dataclass(frozen=True)
class DuplicateReport:
    """
    Report from DuplicateCapabilityDetector.analyze().

    Fields
    ------
    duplicate_capability_id:   capability_id of the existing duplicate.
    proposed_name:             name of the capability being proposed.
    existing_name:             name of the existing capability.
    similarity_score:          0.0-1.0 similarity between proposed and existing.
    match_type:                "exact" (>0.85), "strong" (0.6-0.85),
                               "partial" (0.35-0.6), "none" (<0.35).
    confidence:                confidence in the duplicate finding.
    evidence:                  human-readable evidence of similarity.
    recommendation:            actionable engineering guidance.
    existing_consumers:        entities that already depend on this capability.
    existing_providers:        entities that provide this capability.
    existing_status:           active/deprecated/removed.
    is_deprecated:             True if the existing capability is deprecated.
    """
    duplicate_capability_id: str
    proposed_name: str
    existing_name: str
    similarity_score: float
    match_type: str
    confidence: float
    evidence: tuple[str, ...]
    recommendation: str
    existing_consumers: tuple[str, ...] = ()
    existing_providers: tuple[str, ...] = ()
    existing_status: str = "unknown"
    is_deprecated: bool = False

    @property
    def is_duplicate(self) -> bool:
        return self.match_type in ("exact", "strong")

    @property
    def consumer_count(self) -> int:
        return len(self.existing_consumers)


class DuplicateCapabilityDetector:
    """
    Detects duplicate capabilities before engineering work begins.

    Usage
    -----
    ::

        detector = DuplicateCapabilityDetector()
        reports = detector.analyze(
            catalog=catalog,
            proposed_name="JWT Authentication",
            proposed_tags=("jwt", "authentication"),
        )
        for r in reports:
            if r.is_duplicate:
                print(r.recommendation)
    """

    DETECTION_VERSION: str = "duplicate-detection/1.0"

    # Thresholds
    EXACT_THRESHOLD: float = 0.85
    STRONG_THRESHOLD: float = 0.60
    PARTIAL_THRESHOLD: float = 0.35

    def analyze(
        self,
        catalog: "CapabilityCatalog",
        proposed_name: str,
        proposed_tags: tuple[str, ...] = (),
        top_n: int = 5,
    ) -> tuple[DuplicateReport, ...]:
        """
        Check whether a proposed capability already exists in the catalog.

        Parameters
        ----------
        catalog:         populated CapabilityCatalog.
        proposed_name:   what the developer/AI wants to create.
        proposed_tags:   tags describing the proposed capability.
        top_n:           max reports to return.

        Returns
        -------
        tuple[DuplicateReport, ...] ordered by similarity_score descending.
        """
        proposed_tokens = _tokenize(proposed_name)
        proposed_tag_set = frozenset(t.lower() for t in proposed_tags)
        results: list[tuple[float, DuplicateReport]] = []

        for cap in catalog.list_active():
            report = self._compare(
                cap=cap,
                proposed_name=proposed_name,
                proposed_tokens=proposed_tokens,
                proposed_tag_set=proposed_tag_set,
            )
            if report.similarity_score >= self.PARTIAL_THRESHOLD:
                results.append((report.similarity_score, report))

        # Also check deprecated capabilities (but flag them)
        for cap in catalog.list_deprecated():
            report = self._compare(
                cap=cap,
                proposed_name=proposed_name,
                proposed_tokens=proposed_tokens,
                proposed_tag_set=proposed_tag_set,
            )
            if report.similarity_score >= self.PARTIAL_THRESHOLD:
                results.append((report.similarity_score, report))

        results.sort(key=lambda x: x[0], reverse=True)
        return tuple(r for _, r in results[:top_n])

    def _compare(
        self,
        cap: "RepositoryCapability",
        proposed_name: str,
        proposed_tokens: frozenset[str],
        proposed_tag_set: frozenset[str],
    ) -> DuplicateReport:
        evidence: list[str] = []
        scores: list[float] = []

        # 1. Exact tag match (strongest signal)
        existing_tags = frozenset(t.lower() for t in cap.tags)
        tag_intersection = proposed_tag_set & existing_tags
        if proposed_tag_set and tag_intersection:
            tag_ratio = len(tag_intersection) / len(proposed_tag_set)
            scores.append(tag_ratio * 0.40)
            evidence.append(f"Matching capability tags: {', '.join(sorted(tag_intersection))}")
        else:
            scores.append(0.0)

        # 2. Name token Jaccard
        existing_name_tokens = _tokenize(cap.identity.canonical_name)
        name_j = _jaccard(proposed_tokens, existing_name_tokens)
        if name_j > 0.2:
            shared = proposed_tokens & existing_name_tokens
            evidence.append(f"Shared name tokens: {', '.join(sorted(shared))}")
        scores.append(name_j * 0.35)

        # 3. Category match
        if cap.identity.category:
            cat_tokens = _tokenize(cap.identity.category)
            cat_j = _jaccard(proposed_tokens, cat_tokens)
            if cat_j > 0.3:
                evidence.append(f"Same capability category: {cap.identity.category}")
        scores.append(0.15 if cap.identity.category.lower() in proposed_name.lower() else 0.0)

        # 4. Description token match
        desc_tokens = _tokenize(cap.description)
        desc_j = _jaccard(proposed_tokens, desc_tokens)
        scores.append(desc_j * 0.10)

        total = sum(scores)
        match_type = self._classify_match(total)
        confidence = min(1.0, total * 1.15)
        recommendation = self._make_recommendation(
            cap, proposed_name, match_type, total
        )

        return DuplicateReport(
            duplicate_capability_id=cap.capability_id,
            proposed_name=proposed_name,
            existing_name=cap.identity.canonical_name,
            similarity_score=round(total, 4),
            match_type=match_type,
            confidence=round(confidence, 4),
            evidence=tuple(evidence) if evidence else ("Structural similarity detected.",),
            recommendation=recommendation,
            existing_consumers=cap.consumers,
            existing_providers=cap.providers,
            existing_status=cap.status.value,
            is_deprecated=cap.is_deprecated,
        )

    def _classify_match(self, score: float) -> str:
        if score >= self.EXACT_THRESHOLD:
            return "exact"
        elif score >= self.STRONG_THRESHOLD:
            return "strong"
        elif score >= self.PARTIAL_THRESHOLD:
            return "partial"
        return "none"

    @staticmethod
    def _make_recommendation(
        cap: "RepositoryCapability",
        proposed_name: str,
        match_type: str,
        score: float,
    ) -> str:
        consumer_count = len(cap.consumers)
        consumer_note = (
            f" Used by {consumer_count} module(s)."
            if consumer_count > 0 else ""
        )

        if match_type == "exact":
            return (
                f"Repositories already contain '{cap.identity.canonical_name}'. "
                f"Do NOT create a duplicate '{proposed_name}' — reuse the existing "
                f"implementation.{consumer_note}"
            )
        elif match_type == "strong":
            return (
                f"Existing '{cap.identity.canonical_name}' is very similar to "
                f"'{proposed_name}'. Extend the existing component instead of "
                f"creating new code.{consumer_note}"
            )
        elif match_type == "partial":
            return (
                f"Consider whether '{cap.identity.canonical_name}' can be extended "
                f"to support '{proposed_name}' rather than building a separate "
                f"implementation."
            )
        return "No duplicate detected."

    def find_duplicates(
        self,
        catalog: "CapabilityCatalog",
        min_similarity: float = 0.7,
    ) -> tuple[tuple[str, str], ...]:
        """
        Find pairs of capabilities within the catalog that are similar to
        each other (internal duplicate detection for capability consolidation).

        O(N^2) pairwise comparison. Returns pairs of (cap_id_a, cap_id_b).

        Parameters
        ----------
        catalog:         populated CapabilityCatalog.
        min_similarity:  minimum Jaccard similarity for two capabilities
                         to be considered possibly duplicate.

        Returns
        -------
        tuple of (cap_id_a, cap_id_b) pairs ordered by similarity descending.
        """
        caps = catalog.list_active()
        pairs: list[tuple[float, str, str]] = []

        for i in range(len(caps)):
            for j in range(i + 1, len(caps)):
                a = caps[i]
                b = caps[j]
                name_a = _tokenize(a.identity.canonical_name)
                name_b = _tokenize(b.identity.canonical_name)
                name_sim = _jaccard(name_a, name_b)

                tags_a = frozenset(t.lower() for t in a.tags)
                tags_b = frozenset(t.lower() for t in b.tags)
                tag_sim = _jaccard(tags_a, tags_b) if tags_a and tags_b else 0.0

                combined = name_sim * 0.6 + tag_sim * 0.4
                if combined >= min_similarity:
                    pairs.append((combined, a.capability_id, b.capability_id))

        pairs.sort(key=lambda x: x[0], reverse=True)
        return tuple((a, b) for _, a, b in pairs)