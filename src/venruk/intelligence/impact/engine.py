"""
GA-7F ImpactPlatform — the top-level orchestrator for engineering impact analysis.

This is the unified entry point for all impact analysis and change simulation.
It consumes the GA-7D PlatformResult and delegates to ImpactEngine and
SimulationEngine.

Every future recommendation, AI suggestion, architecture proposal,
refactoring plan, and automated fix must pass through this platform
before being presented to the user.

Usage
-----
::

    platform = EngineeringIntelligencePlatform(context=ctx)
    result = platform.analyze()

    impact_platform = ImpactPlatform()
    analysis = impact_platform.impact("lid.123", result, memory, catalog)
    sim = impact_platform.simulate_change("lid.123", "modify", result, memory, catalog)
    radius = impact_platform.blast_radius("lid.123", result, memory, catalog)
"""
from __future__ import annotations

from typing import Any

from venruk.intelligence.impact.impact import ImpactEngine
from venruk.intelligence.impact.impact_models import (
    IMPACT_VERSION,
    BlastRadius,
    ImpactAnalysis,
    SimulationResult,
)
from venruk.intelligence.impact.simulation import SimulationEngine


class ImpactPlatform:
    """
    Unified impact analysis and change simulation platform.

    This is the permanent API for engineering impact analysis in Venruk.
    Every engineering change proposal must be evaluated through this platform.
    """

    PLATFORM_VERSION: str = IMPACT_VERSION

    def __init__(self) -> None:
        self._impact = ImpactEngine()
        self._simulation = SimulationEngine()

    # ── Primary API ────────────────────────────────────────────────────────

    def impact(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
        entity_type: str = "entity",
    ) -> ImpactAnalysis:
        """
        Full impact analysis for an entity.

        Returns: affected entities, capabilities, decisions, blast radius,
        dependency chain, risk delta, owner impact.
        """
        graph = memory._graph if memory else None

        if entity_type == "capability":
            return self._impact.analyze_capability(
                entity_id, catalog=catalog, platform_result=platform_result,
            )

        return self._impact.analyze_entity(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )

    def blast_radius(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> BlastRadius:
        """Lightweight blast radius only."""
        analysis = self.impact(entity_id, platform_result, memory, catalog)
        return analysis.blast_radius

    def affected_entities(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> tuple[str, ...]:
        """Entities affected if this entity changes."""
        return self.impact(entity_id, platform_result, memory, catalog).affected_entities

    def affected_capabilities(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> tuple[str, ...]:
        """Capabilities affected if this entity changes."""
        return self.impact(entity_id, platform_result, memory, catalog).affected_capabilities

    def affected_decisions(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> tuple[str, ...]:
        return self.impact(entity_id, platform_result, memory, catalog).affected_decisions

    def affected_initiatives(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> tuple[str, ...]:
        return self.impact(entity_id, platform_result, memory, catalog).affected_initiatives

    def dependency_chain(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> tuple[str, ...]:
        """Dependency chain in dependency order."""
        return self.impact(entity_id, platform_result, memory, catalog).dependency_chain

    def impact_summary(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> dict[str, Any]:
        """Human-readable impact summary dict."""
        a = self.impact(entity_id, platform_result, memory, catalog)
        return {
            "entity_id": entity_id,
            "blast_radius": a.blast_radius.level.value,
            "blast_score": a.blast_radius.score,
            "affected_entities": len(a.affected_entities),
            "affected_capabilities": len(a.affected_capabilities),
            "affected_decisions": len(a.affected_decisions),
            "risk_delta": a.risk_delta,
            "confidence": a.confidence,
            "is_critical": a.is_critical,
            "explanation": a.blast_radius.explanation,
        }

    def risk_delta(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> float:
        return self.impact(entity_id, platform_result, memory, catalog).risk_delta

    # ── Simulation API ────────────────────────────────────────────────────

    def simulate_change(
        self,
        entity_id: str,
        change_type: str = "modify",
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> SimulationResult:
        """Simulate a change to an entity."""
        graph = memory._graph if memory else None
        return self._simulation.simulate_change(
            entity_id, change_type,
            graph=graph, catalog=catalog, memory=memory,
            platform_result=platform_result,
        )

    def simulate_capability_change(
        self,
        capability_id: str,
        change_type: str = "modify",
        platform_result: Any = None,
        catalog: Any = None,
    ) -> SimulationResult:
        return self._simulation.simulate_capability_change(
            capability_id, change_type, catalog=catalog,
            platform_result=platform_result,
        )

    def simulate_owner_change(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> SimulationResult:
        graph = memory._graph if memory else None
        return self._simulation.simulate_owner_change(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )

    def simulate_architecture_change(
        self,
        entity_id: str,
        platform_result: Any = None,
        memory: Any = None,
        catalog: Any = None,
    ) -> SimulationResult:
        graph = memory._graph if memory else None
        return self._simulation.simulate_architecture_change(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )