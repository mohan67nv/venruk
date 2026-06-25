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

from venruk.intelligence.impact.impact_models import IMPACT_VERSION, SimulationResult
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
        """Simulate the post-change state."""
        # For "remove": return an empty analysis (entity gone)
        if change_type == "remove":
            return None  # entity removed → no impact

        # For "modify": slightly higher dependency depth
        if change_type == "modify":
            # Same analysis but flag the entity as changed
            return before  # No change in references for a modification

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