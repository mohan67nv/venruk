"""
GA-7C EngineeringRecommendationEngine — deterministic engineering guidance.

This engine produces actionable, evidence-backed recommendations for
engineers based on the capability catalog, duplicate detection, and
repository memory.

Recommendation types
--------------------
1. Reuse existing capability ("Reuse AuthenticationService")
2. Extend existing component ("Extend AuthService with OAuth support")
3. Avoid duplicate capability ("Do NOT create JwtAuth — already exists")
4. Merge duplicated functionality ("Merge PaymentGateway + BillingService")
5. Modernize deprecated implementation ("Upgrade to AuthService v2")
6. Strengthen ownership ("Assign owner to unowned FeatureFlag module")
7. Improve discoverability ("Add tags to CachingService")

Every recommendation must contain:
  - confidence (0.0-1.0)
  - evidence (why this recommendation)
  - reasoning (explainable logic)
  - affected entities (entity IDs)
  - expected engineering impact (estimation)

Deterministic only. No ML. No LLMs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.capabilities.capability_models import RepositoryCapability
    from venruk.intelligence.capabilities.catalog import CapabilityCatalog
    from venruk.intelligence.capabilities.duplicate import DuplicateReport


class RecommendationType(str, Enum):
    """Taxonomy of engineering recommendation categories."""
    REUSE = "reuse"
    EXTEND = "extend"
    AVOID_DUPLICATE = "avoid_duplicate"
    MERGE = "merge"
    MODERNIZE = "modernize"
    STRENGTHEN_OWNERSHIP = "strengthen_ownership"
    IMPROVE_DISCOVERABILITY = "improve_discoverability"
    DEPRECATE = "deprecate"
    DOCUMENT = "document"


class ImpactLevel(str, Enum):
    """Estimated engineering impact of a recommendation."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


@dataclass(frozen=True)
class EngineeringRecommendation:
    """
    A deterministic recommendation for engineers.

    Fields
    ------
    recommendation_id:  deterministic ID.
    recommendation_type: RecommendationType taxonomy value.
    title:             short actionable title.
    description:       detailed explanation of the recommendation.
    confidence:        0.0-1.0.
    evidence:          supporting evidence strings.
    reasoning:         explainable reasoning for this recommendation.
    affected_entity_ids: entity IDs affected by this recommendation.
    capability_id:     related capability, if applicable.
    impact:            ImpactLevel estimation.
    estimated_effort:  human-readable effort estimate.
    produced_at:       UTC timestamp.
    recommendation_version: schema version.
    """
    recommendation_id: str
    recommendation_type: RecommendationType
    title: str
    description: str = ""
    confidence: float = 1.0
    evidence: tuple[str, ...] = ()
    reasoning: str = ""
    affected_entity_ids: tuple[str, ...] = ()
    capability_id: str = ""
    impact: ImpactLevel = ImpactLevel.MEDIUM
    estimated_effort: str = ""
    produced_at: datetime | None = None
    recommendation_version: str = "recommendation/1.0"

    @classmethod
    def build(
        cls,
        rec_type: RecommendationType,
        title: str,
        confidence: float = 1.0,
        description: str = "",
        evidence: tuple[str, ...] = (),
        reasoning: str = "",
        affected_entity_ids: tuple[str, ...] = (),
        capability_id: str = "",
        impact: ImpactLevel = ImpactLevel.MEDIUM,
        estimated_effort: str = "",
    ) -> "EngineeringRecommendation":
        rid = f"rec.{abs(hash(rec_type.value + '::' + title)) % 10 ** 12}"
        return cls(
            recommendation_id=rid,
            recommendation_type=rec_type,
            title=title,
            description=description,
            confidence=confidence,
            evidence=evidence,
            reasoning=reasoning,
            affected_entity_ids=affected_entity_ids,
            capability_id=capability_id,
            impact=impact,
            estimated_effort=estimated_effort,
            produced_at=datetime.now(UTC),
        )

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.7


class EngineeringRecommendationEngine:
    """
    Produces deterministic engineering recommendations from capability
    intelligence.

    All recommendations are evidence-backed, explainable, and actionable.

    Usage
    -----
    ::

        engine = EngineeringRecommendationEngine()
        recs = engine.recommend_from_duplicates(catalog, duplicate_reports)
        for r in recs:
            print(f"{r.recommendation_type.value}: {r.title}")
    """

    RECOMMENDER_VERSION: str = "recommender/1.0"

    def recommend_reuse(
        self,
        capability: "RepositoryCapability",
    ) -> EngineeringRecommendation:
        """Recommend reusing an existing capability."""
        consumer_count = len(capability.consumers)
        return EngineeringRecommendation.build(
            rec_type=RecommendationType.REUSE,
            title=f"Reuse '{capability.identity.canonical_name}'",
            confidence=min(1.0, capability.confidence + 0.1 * capability.scan_count),
            description=(
                f"The repository already contains '{capability.identity.canonical_name}' "
                f"({capability.identity.category}). "
                + (f"{consumer_count} module(s) depend on it. " if consumer_count > 0 else "")
                + "Reusing avoids duplication and leverages proven implementations."
            ),
            evidence=(
                f"Capability detected: {capability.identity.canonical_name}",
                f"Category: {capability.identity.category}",
                f"Seen in {capability.scan_count} scan(s)",
                *capability.evidence[:2],
            ),
            reasoning=f"Existing {capability.identity.category} capability with {consumer_count} consumers — reuse is cheaper than rebuild.",
            affected_entity_ids=capability.providers,
            capability_id=capability.capability_id,
            impact=ImpactLevel.HIGH,
            estimated_effort="Low — import existing module",
        )

    def recommend_from_duplicates(
        self,
        catalog: "CapabilityCatalog",
        reports: tuple["DuplicateReport", ...],
    ) -> tuple[EngineeringRecommendation, ...]:
        """Produce recommendations from duplicate detection reports."""
        recs: list[EngineeringRecommendation] = []
        for report in reports:
            if report.match_type in ("exact", "strong"):
                cap = catalog.find(report.duplicate_capability_id)
                if cap:
                    recs.append(
                        EngineeringRecommendation.build(
                            rec_type=RecommendationType.AVOID_DUPLICATE,
                            title=f"Use existing '{report.existing_name}' instead of creating '{report.proposed_name}'",
                            confidence=report.confidence,
                            description=report.recommendation,
                            evidence=report.evidence,
                            reasoning=(
                                f"Similarity to existing capability: {report.similarity_score:.0%}. "
                                f"{report.consumer_count} existing consumers."
                            ),
                            affected_entity_ids=report.existing_providers,
                            capability_id=report.duplicate_capability_id,
                            impact=ImpactLevel.CRITICAL,
                            estimated_effort="Zero — reuse existing implementation",
                        )
                    )
        return tuple(recs)

    def recommend_merge_duplicates(
        self,
        duplicate_pairs: tuple[tuple[str, str], ...],
        catalog: "CapabilityCatalog",
    ) -> tuple[EngineeringRecommendation, ...]:
        """Recommend merging duplicate capabilities."""
        recs: list[EngineeringRecommendation] = []
        for cap_a_id, cap_b_id in duplicate_pairs:
            cap_a = catalog.find(cap_a_id)
            cap_b = catalog.find(cap_b_id)
            if cap_a and cap_b:
                recs.append(
                    EngineeringRecommendation.build(
                        rec_type=RecommendationType.MERGE,
                        title=f"Merge '{cap_a.identity.canonical_name}' and '{cap_b.identity.canonical_name}'",
                        confidence=0.7,
                        description=(
                            f"'{cap_a.identity.canonical_name}' and "
                            f"'{cap_b.identity.canonical_name}' appear to serve "
                            f"the same purpose. Consider consolidating into a "
                            f"single capability."
                        ),
                        evidence=(
                            f"Similar capability names detected",
                            f"Both in category: {cap_a.identity.category}",
                        ),
                        reasoning="Duplicate capabilities fragment ownership, increase maintenance cost, and confuse developers.",
                        affected_entity_ids=(),
                        impact=ImpactLevel.MEDIUM,
                        estimated_effort="Medium — requires consolidation and migration",
                    )
                )
        return tuple(recs)

    def recommend_modernize(
        self,
        deprecated_capabilities: tuple["RepositoryCapability", ...],
    ) -> tuple[EngineeringRecommendation, ...]:
        """Recommend modernizing deprecated capabilities."""
        recs: list[EngineeringRecommendation] = []
        for cap in deprecated_capabilities:
            replacement_note = ""
            if cap.replacement_id:
                replacement_note = f" Replacement: {cap.replacement_id}."
            recs.append(
                EngineeringRecommendation.build(
                    rec_type=RecommendationType.MODERNIZE,
                    title=f"Modernize '{cap.identity.canonical_name}'",
                    confidence=0.9,
                    description=(
                        f"The '{cap.identity.canonical_name}' capability is deprecated. "
                        f"Consumers should migrate to the replacement.{replacement_note}"
                    ),
                    evidence=(f"Capability status: {cap.status.value}",),
                    reasoning="Deprecated capabilities accumulate technical debt and security risk.",
                    affected_entity_ids=cap.consumers,
                    capability_id=cap.capability_id,
                    impact=ImpactLevel.HIGH,
                    estimated_effort="Depends on consumer count",
                )
            )
        return tuple(recs)

    def recommend_improve_discoverability(
        self,
        catalog: "CapabilityCatalog",
    ) -> tuple[EngineeringRecommendation, ...]:
        """Recommend adding tags to capabilities with low discoverability."""
        recs: list[EngineeringRecommendation] = []
        for cap in catalog.list_active():
            if len(cap.tags) < 2:
                recs.append(
                    EngineeringRecommendation.build(
                        rec_type=RecommendationType.IMPROVE_DISCOVERABILITY,
                        title=f"Improve discoverability of '{cap.identity.canonical_name}'",
                        confidence=0.6,
                        description=(
                            f"'{cap.identity.canonical_name}' has only {len(cap.tags)} tag(s). "
                            f"Adding more tags improves AI Copilot and developer discoverability."
                        ),
                        evidence=(f"Tags: {', '.join(cap.tags) if cap.tags else 'none'}",),
                        reasoning="Poorly-tagged capabilities are invisible to KnowledgeReuseEngine and DuplicateCapabilityDetector.",
                        affected_entity_ids=(),
                        capability_id=cap.capability_id,
                        impact=ImpactLevel.LOW,
                        estimated_effort="Minutes — add descriptive tags",
                    )
                )
        return tuple(recs)

    def all_recommendations(
        self,
        catalog: "CapabilityCatalog",
        duplicate_reports: tuple["DuplicateReport", ...] = (),
        duplicate_pairs: tuple[tuple[str, str], ...] = (),
    ) -> tuple[EngineeringRecommendation, ...]:
        """
        Produce all recommendations from the current capability state.

        Aggregates reuse, avoid-duplicate, merge, modernize,
        and discoverability recommendations.

        O(N) where N = number of capabilities.
        """
        all_recs: list[EngineeringRecommendation] = []

        # Reuse recommendations for high-confidence active capabilities
        for cap in catalog.list_active():
            if cap.confidence >= 0.7 and cap.is_persistent:
                all_recs.append(self.recommend_reuse(cap))

        # Avoid-duplicate from duplicate reports
        all_recs.extend(self.recommend_from_duplicates(catalog, duplicate_reports))

        # Merge duplicate capabilities
        all_recs.extend(self.recommend_merge_duplicates(duplicate_pairs, catalog))

        # Modernize deprecated
        all_recs.extend(self.recommend_modernize(catalog.list_deprecated()))

        # Improve discoverability
        all_recs.extend(self.recommend_improve_discoverability(catalog))

        return tuple(all_recs)