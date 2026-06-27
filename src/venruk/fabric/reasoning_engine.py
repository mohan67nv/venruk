"""GA-8C — OrganizationReasoningEngine.

Deterministic reasoning across federated organization knowledge.
NO AI. NO ML. NO LLMs. Pure rule-based engineering intelligence.

Architecture
------------
Input:  KnowledgeFederationResult (from GA-8B)
Rules:  5 deterministic rules applied in sequence
Output: OrganizationReasoningResult

Rules implemented
-----------------
1. DuplicationRule        — same capability in 3+ repos → CONSOLIDATION decision
2. OwnershipGapRule       — shared entity with no team owner → OWNERSHIP_GAP decision
3. StandardDivergenceRule — same capability type in 4+ repos → STANDARD_DIVERGENCE
4. IsolationRule          — repos sharing no capabilities → REPOSITORY_ISOLATION insight
5. ConcentrationRule      — single entity in 70%+ of repos → KNOWLEDGE_CONCENTRATION insight

Recommendations are generated from decisions:
- CONSOLIDATION → "Consolidate into shared platform service"
- OWNERSHIP_GAP → "Assign team ownership"
- STANDARD_DIVERGENCE → "Adopt organization standard"

Performance
-----------
Stateless engine. Each rule runs O(E) where E = entity count.
No global graph traversal. Lazy: only runs when called.
Results should be cached by the Fabric layer (GA-8D).
"""
from __future__ import annotations

from typing import Any

from venruk.fabric.reasoning import (
    OrganizationDecision,
    OrganizationDecisionType,
    OrganizationDecisionPriority,
    OrganizationEvidence,
    OrganizationInsight,
    OrganizationRecommendation,
    OrganizationReasoningResult,
)


# ── Threshold constants ───────────────────────────────────────────────────────
_DUPLICATION_THRESHOLD = 3       # same entity in 3+ repos → duplication
_DIVERGENCE_THRESHOLD = 4        # same type, 4+ instances → divergence
_CONCENTRATION_THRESHOLD = 0.70  # entity in 70%+ of repos → concentration


class OrganizationReasoningEngine:
    """Deterministic organization-level reasoning over federated knowledge.

    Usage
    -----
    engine = OrganizationReasoningEngine()
    result = engine.reason(federation_result, organization_id="acme")
    for decision in result.high_priority_decisions:
        print(decision.title)
    """

    def reason(
        self,
        federation_result: Any,
        organization_id: str = "",
    ) -> OrganizationReasoningResult:
        """Run all reasoning rules over federated organization knowledge.

        Parameters
        ----------
        federation_result: KnowledgeFederationResult from GA-8B
        organization_id:   organization identifier

        Returns
        -------
        OrganizationReasoningResult with decisions, insights, recommendations.
        """
        entities = tuple(getattr(federation_result, "entities", ()) or ())
        repo_count = getattr(federation_result, "sources_count", 0)

        decisions: list[OrganizationDecision] = []
        insights: list[OrganizationInsight] = []
        rules_fired = 0

        # Rule 1: Duplication
        dup_decisions = self._duplication_rule(entities)
        decisions.extend(dup_decisions)
        if dup_decisions:
            rules_fired += 1

        # Rule 2: Ownership gap
        gap_decisions = self._ownership_gap_rule(entities)
        decisions.extend(gap_decisions)
        if gap_decisions:
            rules_fired += 1

        # Rule 3: Standard divergence
        div_decisions = self._standard_divergence_rule(entities)
        decisions.extend(div_decisions)
        if div_decisions:
            rules_fired += 1

        # Rule 4: Repository isolation
        iso_insights = self._isolation_rule(entities, repo_count)
        insights.extend(iso_insights)
        if iso_insights:
            rules_fired += 1

        # Rule 5: Knowledge concentration
        conc_insights = self._concentration_rule(entities, repo_count)
        insights.extend(conc_insights)
        if conc_insights:
            rules_fired += 1

        # Generate recommendations from decisions
        recs = self._generate_recommendations(decisions)

        return OrganizationReasoningResult.build(
            organization_id=organization_id,
            decisions=tuple(decisions),
            insights=tuple(insights),
            recommendations=tuple(recs),
            rules_fired=rules_fired,
            entities_analyzed=len(entities),
            repos_analyzed=repo_count,
        )

    def decisions(
        self, federation_result: Any, organization_id: str = ""
    ) -> tuple[OrganizationDecision, ...]:
        return self.reason(federation_result, organization_id).decisions

    def insights(
        self, federation_result: Any, organization_id: str = ""
    ) -> tuple[OrganizationInsight, ...]:
        return self.reason(federation_result, organization_id).insights

    def recommendations(
        self, federation_result: Any, organization_id: str = ""
    ) -> tuple[OrganizationRecommendation, ...]:
        return self.reason(federation_result, organization_id).recommendations

    # ── Rule 1: Duplication ───────────────────────────────────────────────────

    def _duplication_rule(
        self, entities: tuple[Any, ...]
    ) -> list[OrganizationDecision]:
        """Same entity in 3+ repos → CONSOLIDATION decision."""
        decisions = []
        for entity in entities:
            repo_ids = tuple(getattr(entity, "repo_ids", ()) or ())
            if len(repo_ids) < _DUPLICATION_THRESHOLD:
                continue
            name = getattr(entity, "entity_name", "")
            etype = getattr(entity, "entity_type", "")
            confidence = min(1.0, 0.6 + len(repo_ids) * 0.05)
            ev = OrganizationEvidence.build(
                entity_name=name,
                entity_type=etype,
                contributing_repos=repo_ids,
                rule_id="duplication-rule",
                observation=(
                    f"'{name}' ({etype}) exists in {len(repo_ids)} repositories: "
                    f"{', '.join(repo_ids[:5])}{'...' if len(repo_ids) > 5 else ''}"
                ),
                strength=confidence,
            )
            decisions.append(
                OrganizationDecision.build(
                    decision_type=OrganizationDecisionType.CONSOLIDATION,
                    title=f"Consolidate '{name}' ({len(repo_ids)} implementations)",
                    description=(
                        f"'{name}' ({etype}) is independently implemented in "
                        f"{len(repo_ids)} repositories. Consolidating into a "
                        f"shared service would eliminate {len(repo_ids)-1} duplicate "
                        f"implementations."
                    ),
                    priority=(
                        OrganizationDecisionPriority.HIGH
                        if len(repo_ids) >= 5
                        else OrganizationDecisionPriority.MEDIUM
                    ),
                    affected_repo_ids=repo_ids,
                    evidence=(ev,),
                    rule_id="duplication-rule",
                    confidence=confidence,
                    estimated_value="high" if len(repo_ids) >= 5 else "medium",
                )
            )
        return decisions

    # ── Rule 2: Ownership gap ─────────────────────────────────────────────────

    def _ownership_gap_rule(
        self, entities: tuple[Any, ...]
    ) -> list[OrganizationDecision]:
        """Shared entity (2+ repos) with no team owner → OWNERSHIP_GAP."""
        decisions = []
        for entity in entities:
            repo_ids = tuple(getattr(entity, "repo_ids", ()) or ())
            if len(repo_ids) < 2:
                continue
            # Check if any source has an "owner:" tag
            tags = getattr(entity, "capability_tags", ()) or ()
            has_owner = any(str(t).lower().startswith("owner:") for t in tags)
            if has_owner:
                continue
            name = getattr(entity, "entity_name", "")
            etype = getattr(entity, "entity_type", "")
            ev = OrganizationEvidence.build(
                entity_name=name,
                entity_type=etype,
                contributing_repos=repo_ids,
                rule_id="ownership-gap-rule",
                observation=(
                    f"'{name}' is shared across {len(repo_ids)} repos "
                    f"but has no declared team owner."
                ),
                strength=0.85,
            )
            decisions.append(
                OrganizationDecision.build(
                    decision_type=OrganizationDecisionType.OWNERSHIP_GAP,
                    title=f"Assign ownership for '{name}'",
                    description=(
                        f"'{name}' is shared across {len(repo_ids)} repositories "
                        f"but has no declared engineering team owner. "
                        f"Unclear ownership creates maintenance risk."
                    ),
                    priority=OrganizationDecisionPriority.MEDIUM,
                    affected_repo_ids=repo_ids,
                    evidence=(ev,),
                    rule_id="ownership-gap-rule",
                    confidence=0.85,
                    estimated_value="medium",
                )
            )
        return decisions

    # ── Rule 3: Standard divergence ───────────────────────────────────────────

    def _standard_divergence_rule(
        self, entities: tuple[Any, ...]
    ) -> list[OrganizationDecision]:
        """Same entity_type in 4+ repos without convergence → STANDARD_DIVERGENCE."""
        from collections import defaultdict
        type_repos: defaultdict[str, set[str]] = defaultdict(set)
        type_names: defaultdict[str, set[str]] = defaultdict(set)
        for entity in entities:
            etype = getattr(entity, "entity_type", "")
            if not etype:
                continue
            for repo_id in (getattr(entity, "repo_ids", ()) or ()):
                type_repos[etype].add(repo_id)
            type_names[etype].add(getattr(entity, "entity_name", ""))

        decisions = []
        for etype, repos in type_repos.items():
            if len(repos) < _DIVERGENCE_THRESHOLD:
                continue
            names = sorted(type_names[etype])
            confidence = min(0.95, 0.5 + len(repos) * 0.03)
            repo_ids = tuple(sorted(repos))
            ev = OrganizationEvidence.build(
                entity_name=etype,
                entity_type=etype,
                contributing_repos=repo_ids,
                rule_id="standard-divergence-rule",
                observation=(
                    f"Entity type '{etype}' has {len(names)} distinct implementations "
                    f"across {len(repos)} repositories."
                ),
                strength=confidence,
            )
            decisions.append(
                OrganizationDecision.build(
                    decision_type=OrganizationDecisionType.STANDARD_DIVERGENCE,
                    title=f"Standardize '{etype}' implementations ({len(repos)} repos)",
                    description=(
                        f"'{etype}' is implemented {len(names)} different ways across "
                        f"{len(repos)} repositories. "
                        f"Adopting an organization standard would reduce maintenance burden."
                    ),
                    priority=OrganizationDecisionPriority.MEDIUM,
                    affected_repo_ids=repo_ids,
                    evidence=(ev,),
                    rule_id="standard-divergence-rule",
                    confidence=confidence,
                    estimated_value="medium",
                )
            )
        return decisions

    # ── Rule 4: Repository isolation ─────────────────────────────────────────

    def _isolation_rule(
        self, entities: tuple[Any, ...], total_repos: int
    ) -> list[OrganizationInsight]:
        """Repos with no shared entities → REPOSITORY_ISOLATION insight."""
        if total_repos < 2:
            return []
        # Build set of repos that appear in multi-repo entities
        connected_repos: set[str] = set()
        for entity in entities:
            repo_ids = tuple(getattr(entity, "repo_ids", ()) or ())
            if len(repo_ids) >= 2:
                connected_repos.update(repo_ids)

        # Count of isolated repos (don't appear in any shared entity)
        # We only know repos from entities, so this is approximate
        all_repos: set[str] = set()
        for entity in entities:
            all_repos.update(getattr(entity, "repo_ids", ()) or ())
        isolated = all_repos - connected_repos

        if not isolated:
            return []

        return [
            OrganizationInsight.build(
                insight_type="repository_isolation",
                title=f"{len(isolated)} isolated repositor{'y' if len(isolated)==1 else 'ies'}",
                description=(
                    f"{len(isolated)} repositor{'y' if len(isolated)==1 else 'ies'} "
                    f"share{'s' if len(isolated)==1 else ''} no capabilities with the rest of the organization. "
                    f"Review whether these are intentionally isolated or could benefit from shared platform services."
                ),
                related_repo_ids=tuple(sorted(isolated)),
                metric_value=float(len(isolated)),
                metric_unit="repositories",
                confidence=0.9,
            )
        ]

    # ── Rule 5: Knowledge concentration ──────────────────────────────────────

    def _concentration_rule(
        self, entities: tuple[Any, ...], total_repos: int
    ) -> list[OrganizationInsight]:
        """Entity in 70%+ of org repos → KNOWLEDGE_CONCENTRATION insight."""
        if total_repos < 3:
            return []
        insights = []
        for entity in entities:
            repo_ids = tuple(getattr(entity, "repo_ids", ()) or ())
            if not repo_ids:
                continue
            fraction = len(repo_ids) / total_repos
            if fraction < _CONCENTRATION_THRESHOLD:
                continue
            name = getattr(entity, "entity_name", "")
            etype = getattr(entity, "entity_type", "")
            pct = round(fraction * 100)
            insights.append(
                OrganizationInsight.build(
                    insight_type="knowledge_concentration",
                    title=f"'{name}' is ubiquitous ({pct}% of organization)",
                    description=(
                        f"'{name}' ({etype}) is present in {len(repo_ids)} of "
                        f"{total_repos} repositories ({pct}%). "
                        f"This is a high-value shared capability and a candidate "
                        f"for organization-level platform ownership."
                    ),
                    related_repo_ids=repo_ids,
                    related_entities=(name,),
                    metric_value=fraction,
                    metric_unit="fraction_of_org",
                    confidence=0.92,
                )
            )
        return insights

    # ── Recommendations from decisions ───────────────────────────────────────

    def _generate_recommendations(
        self, decisions: list[OrganizationDecision]
    ) -> list[OrganizationRecommendation]:
        """Generate actionable recommendations from decisions."""
        recs = []
        for d in decisions:
            if d.decision_type == OrganizationDecisionType.CONSOLIDATION.value:
                recs.append(
                    OrganizationRecommendation.build(
                        recommendation_type="consolidate_capability",
                        title=f"Extract shared service: {d.title}",
                        action=(
                            "Create a single authoritative implementation "
                            "and migrate all consumers to use it."
                        ),
                        rationale=d.description,
                        priority=OrganizationDecisionPriority(d.priority),
                        affected_repo_ids=d.affected_repo_ids,
                        decision_ids=(d.identity,),
                        expected_impact="high",
                        effort="months" if len(d.affected_repo_ids) >= 5 else "weeks",
                        confidence=d.confidence.score,
                    )
                )
            elif d.decision_type == OrganizationDecisionType.OWNERSHIP_GAP.value:
                recs.append(
                    OrganizationRecommendation.build(
                        recommendation_type="assign_ownership",
                        title=f"Assign team owner: {d.title}",
                        action="Declare a primary engineering team as the owner.",
                        rationale=d.description,
                        priority=OrganizationDecisionPriority(d.priority),
                        affected_repo_ids=d.affected_repo_ids,
                        decision_ids=(d.identity,),
                        expected_impact="medium",
                        effort="days",
                        confidence=d.confidence.score,
                    )
                )
            elif d.decision_type == OrganizationDecisionType.STANDARD_DIVERGENCE.value:
                recs.append(
                    OrganizationRecommendation.build(
                        recommendation_type="adopt_standard",
                        title=f"Adopt organization standard: {d.title}",
                        action=(
                            "Select the best existing implementation as the organization "
                            "standard and deprecate the others."
                        ),
                        rationale=d.description,
                        priority=OrganizationDecisionPriority(d.priority),
                        affected_repo_ids=d.affected_repo_ids,
                        decision_ids=(d.identity,),
                        expected_impact="medium",
                        effort="weeks",
                        confidence=d.confidence.score,
                    )
                )
        return recs