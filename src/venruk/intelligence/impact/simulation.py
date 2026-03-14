"""
GA-7F SimulationEngine — deterministic what-if change simulation.

This engine answers "What happens if I modify/remove/split/merge this
entity?" by comparing pre-change and post-change impact analyses.

No AI. No prediction models. Pure knowledge-graph-based simulation.

Simulation strategy
-------------------
1. Compute before_impact: current ImpactAnalysis for the entity.
2. Hypothesize the change (modify/remove/split/merge/replace).
3. Compute after_impact: ImpactAnalysis with the hypothetical state.
   - For remove: entity is removed from graph → chain is empty, caps lose the entity.
   - For split: entity is split into two → consumers double.
   - For merge: two entities become one → consumers combine.
4. Compare before/after to produce SimulationResult with risk delta.

Limitations (honest assessment)
--------------------------------
This is a deterministic structural simulation — it cannot predict
runtime behavior, performance impact, or semantic correctness changes.
It answers "How many things reference this?" not "Will it break?"
Future versions (GA-9/GA-10) can layer ML-based prediction on top
of this structural foundation.
"""
from __future__ import annotations

from typing import Any

from venruk.intelligence.impact.impact_models import (
    IMPACT_VERSION,
    BlastRadius,
    BlastRadiusLevel,
    ImpactAnalysis,
    SimulationResult,
)
from venruk.intelligence.impact.impact import ImpactEngine


class SimulationEngine:
    """
    Deterministic what-if change simulation.

    Usage
    -----
    ::

        engine = SimulationEngine()
        result = engine.simulate_change(
            "lid.123", "modify",
            graph=memory._graph, catalog=catalog, memory=memory,
            platform_result=result,
        )
        print(f"Safe: {result.is_safe}, Risk increase: {result.risk_increase}")
    """

    SIMULATION_VERSION: str = IMPACT_VERSION

    def __init__(self):
        self._impact = ImpactEngine()

    def simulate_change(
        self,
        entity_id: str,
        change_type: str = "modify",
        graph: Any = None,
        catalog: Any = None,
        memory: Any = None,
        platform_result: Any = None,
    ) -> SimulationResult:
        """
        Simulate a change to an entity.

        Parameters
        ----------
        entity_id:        entity to simulate change on.
        change_type:      "modify", "remove", "split", "merge", "replace".
        graph/catalog/memory/platform_result: existing intelligence.

        Returns
        -------
        SimulationResult with before/after impact comparison.
        """
        # Before: current impact analysis
        before = self._impact.analyze_entity(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )

        # After: simulate the change
        after = self._simulate(before, entity_id, change_type, graph, catalog, memory)

        # Recommendations based on blast radius change
        recs = self._recommend(before, after)

        return SimulationResult.build(
            entity_id=entity_id,
            change_type=change_type,
            before=before,
            after=after,
            impacted_entities=after.affected_entities if after else (),
            recommendations=recs,
        )

    def simulate_capability_change(
        self,
        capability_id: str,
        change_type: str = "modify",
        catalog: Any = None,
        platform_result: Any = None,
    ) -> SimulationResult:
        """Simulate a capability change."""
        before = self._impact.analyze_capability(
            capability_id, catalog=catalog, platform_result=platform_result,
        )
        recs: tuple[str, ...] = ()
        if before.has_impact:
            recs = (
                f"{len(before.affected_entities)} entities depend on this capability.",
                f"Review consumers before making this change.",
            )
        return SimulationResult.build(
            entity_id=capability_id,
            change_type=change_type,
            before=before,
            impacted_entities=before.affected_entities,
            recommendations=recs,
        )

    def simulate_owner_change(
        self,
        entity_id: str,
        graph: Any = None,
        catalog: Any = None,
        memory: Any = None,
        platform_result: Any = None,
    ) -> SimulationResult:
        """Simulate an owner change."""
        before = self._impact.analyze_entity(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )
        owner_count = len(before.owner_impact)
        recs: tuple[str, ...] = ()
        if owner_count > 0:
            recs = (
                f"{owner_count} owner(s) currently assigned.",
                "Ownership change may require approval from affected teams.",
            )
        return SimulationResult.build(
            entity_id=entity_id,
            change_type="ownership_change",
            before=before,
            impacted_entities=before.affected_entities,
            recommendations=recs,
        )

    def simulate_architecture_change(
        self,
        entity_id: str,
        graph: Any = None,
        catalog: Any = None,
        memory: Any = None,
        platform_result: Any = None,
    ) -> SimulationResult:
        """Simulate an architecture change."""
        before = self._impact.analyze_entity(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )
        return SimulationResult.build(
            entity_id=entity_id,
            change_type="architecture_change",
            before=before,
            impacted_entities=before.affected_entities,
            recommendations=(
                f"Blast radius: {before.blast_radius.level.value.upper()}",
                f"{before.blast_radius.affected_entity_count} entities in dependency chain.",
            ),
        )

    # ── Internal ───────────────────────────────────────────────────────────

    def _simulate(
        self,
        before: Any,
        entity_id: str,
        change_type: str,
        graph: Any,
        catalog: Any,
        memory: Any,
    ) -> Any | None:
        """Simulate the post-change state deterministically.

        modify:  simulate propagation through consumer edges
        remove:  entity is removed → empty dependency chain
        split:   entity's consumers double (conservative estimate)
        merge:   entity's consumers combine
        replace: entity is swapped — same consumer count, different entity_id
        """
        if change_type == "remove":
            # Entity removed — consumers lose this provider
            if before is None:
                return None
            empty_br = BlastRadius(
                level=BlastRadiusLevel.NONE,
                explanation="Entity removed — zero blast radius after removal.",
            )
            return ImpactAnalysis.build(
                entity_id=entity_id,
                entity_type=before.entity_type,
                blast_radius=empty_br,
                affected_entities=(),
                confidence=0.5,
            )

        if change_type == "modify":
            # Modification: propagate impact based on number of consumers affected
            # Conservative model: blast radius increases proportional to consumer count
            if before is None:
                return None
            consumer_count = len(before.affected_entities) + len(before.affected_capabilities)
            adjusted_br = BlastRadius.compute(
                dependency_depth=before.blast_radius.dependency_depth,
                affected_entity_count=consumer_count,
                capability_references=before.blast_radius.capability_references + 1,
                owner_spread=before.blast_radius.owner_spread,
                reasoning_references=before.blast_radius.reasoning_references,
            )
            recs = tuple()
            if before.affected_entities:
                recs = (f"{len(before.affected_entities)} entities in dependency chain will be impacted.",)
            return ImpactAnalysis.build(
                entity_id=entity_id,
                entity_type=before.entity_type,
                blast_radius=adjusted_br,
                affected_entities=before.affected_entities,
                affected_capabilities=before.affected_capabilities,
                affected_patterns=before.affected_patterns,
                affected_decisions=before.affected_decisions,
                affected_recommendations=before.affected_recommendations,
                affected_initiatives=before.affected_initiatives,
                dependency_chain=before.dependency_chain,
                owner_impact=before.owner_impact,
                confidence=min(0.85, 0.5 + consumer_count * 0.05),
            )

        if change_type == "split":
            # Entity split into two — consumers roughly double
            if before is None:
                return None
            doubled_entities = len(before.affected_entities) * 2
            adjusted_br = BlastRadius.compute(
                dependency_depth=before.blast_radius.dependency_depth + 1,
                affected_entity_count=doubled_entities,
                capability_references=before.blast_radius.capability_references + 1,
                owner_spread=before.blast_radius.owner_spread + 1,
            )
            return ImpactAnalysis.build(
                entity_id=entity_id,
                entity_type=before.entity_type,
                blast_radius=adjusted_br,
                affected_entities=before.affected_entities,
                confidence=min(0.8, 0.4 + doubled_entities * 0.02),
            )

        if change_type == "merge":
            # Two entities merge — consumers combine
            if before is None:
                return None
            combined_count = max(1, len(before.affected_entities))
            adjusted_br = BlastRadius.compute(
                dependency_depth=before.blast_radius.dependency_depth + 1,
                affected_entity_count=combined_count,
                capability_references=before.blast_radius.capability_references + 2,
                owner_spread=before.blast_radius.owner_spread,
            )
            return ImpactAnalysis.build(
                entity_id=entity_id,
                entity_type=before.entity_type,
                blast_radius=adjusted_br,
                affected_entities=before.affected_entities,
                confidence=min(0.8, 0.4 + combined_count * 0.02),
            )

        # Unknown change type — treat as identity (no propagation)
        return before

    @staticmethod
    def _recommend(before: Any, after: Any) -> tuple[str, ...]:
        recs: list[str] = []
        if before is None:
            return ("No impact data available.",)

        level = before.blast_radius.level.value
        if level == "critical":
            recs.append("CRITICAL blast radius — require architecture review.")
            recs.append("Notify all affected team owners before proceeding.")
        elif level == "high":
            recs.append("HIGH blast radius — recommend impact review.")
        elif level == "medium":
            recs.append("MEDIUM impact — verify affected capabilities.")

        if before.affected_entities:
            recs.append(
                f"{len(before.affected_entities)} entities in dependency chain."
            )
        if before.affected_capabilities:
            recs.append(
                f"{len(before.affected_capabilities)} capabilities affected."
            )

        if not recs:
            recs.append("Low impact — safe to proceed.")

        return tuple(recs)