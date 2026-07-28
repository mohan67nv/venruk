"""ENG-0100 — Intelligence Coordinator facade (Sprint 1.5 + Sprint 2)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.contracts.intelligence_bundle import validate_intelligence_bundle
from venruk.intelligence.capability_intelligence import (
    CapabilityMaturityReport,
    capability_maturity_report,
)
from venruk.intelligence.domains.registry import (
    INTELLIGENCE_DOMAINS,
    derive_intelligence_domain,
)
from venruk.intelligence.fleet_pattern_aggregator import (
    FleetPatternAggregator,
    FleetPatternStats,
    get_fleet_pattern_aggregator,
)
from venruk.intelligence.knowledge_graph_query import GraphQueryResult, query_knowledge_graph
from venruk.intelligence.services.bundle import IntelligenceBundle, _build_intelligence_bundle
from venruk.platform.eng_capability_registry import EngCapabilityRegistry

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


class IntelligenceCoordinator:
    """
    Coordinates intelligence derivation and ENG-0100…0114 registry binding.

    Production surfaces SHOULD derive intelligence through PlatformCoreCoordinator
    which delegates here — not by calling ``derive_intelligence`` directly.
    """

    ENG_ID = "ENG-0100"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
        fleet_aggregator: FleetPatternAggregator | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._registry = capability_registry or core_coordinator.capability_registry
        self._fleet = fleet_aggregator
        self._register_intelligence_capabilities()

    def _register_intelligence_capabilities(self) -> None:
        """Bind ENG-0100…0114 metadata into ENG-0008 registry."""
        self._registry.register_intelligence_capabilities()
        from dataclasses import replace

        from venruk.platform.eng_capability_catalog import EngCapabilityRecord

        self._registry.register(
            EngCapabilityRecord(
                eng_id="ENG-0114",
                name="Capability Intelligence",
                layer="platform_intelligence",
                module="venruk.intelligence.capability_intelligence",
                status="partial",
                vpas_doc="34_CAPABILITY_INTELLIGENCE.md",
                dependencies=("ENG-0008",),
            )
        )

    def derive(
        self,
        workspace: EngineeringWorkspace,
        *,
        project_root: Path | str | None = None,
        trend_series: dict[str, list[dict[str, Any]]] | None = None,
    ) -> IntelligenceBundle:
        bundle = _build_intelligence_bundle(
            workspace,
            project_root=project_root,
            trend_series=trend_series,
        )
        validate_intelligence_bundle(bundle.to_dict())
        return bundle

    def derive_domain(
        self,
        eng_id: str,
        workspace: EngineeringWorkspace,
        *,
        project_root: Path | str | None = None,
        trend_series: dict[str, list[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        return derive_intelligence_domain(
            eng_id,
            workspace,
            project_root=project_root,
            trend_series=trend_series,
        )

    def query_knowledge_graph(
        self,
        workspace: EngineeringWorkspace,
        *,
        kind: str = "summary",
        node_type: str | None = None,
        node_id: str | None = None,
    ) -> GraphQueryResult:
        return query_knowledge_graph(
            workspace,
            kind=kind,  # type: ignore[arg-type]
            node_type=node_type,
            node_id=node_id,
        )

    def capability_maturity_report(self, *, layer: str | None = None) -> CapabilityMaturityReport:
        return capability_maturity_report(self._registry, layer=layer)

    def fleet_aggregator(self, project_root: Path | str | None = None) -> FleetPatternAggregator:
        if self._fleet is not None:
            return self._fleet
        root = Path(project_root or ".").resolve()
        return get_fleet_pattern_aggregator(root)

    def get_fleet_stats(
        self,
        rule_id: str,
        *,
        project_root: Path | str | None = None,
    ) -> FleetPatternStats:
        return self.fleet_aggregator(project_root).get_fleet_stats(rule_id)

    def record_fleet_outcome(
        self,
        rule_id: str,
        outcome: str,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        self.fleet_aggregator(project_root).record_outcome(
            rule_id,
            outcome,  # type: ignore[arg-type]
        )

    def registered_intelligence_ids(self) -> list[str]:
        return [
            rec.eng_id
            for rec in self._registry.list_by_layer("platform_intelligence")
        ]

    def list_domains(self) -> list[dict[str, str]]:
        return [
            {"eng_id": spec.eng_id, "name": spec.name}
            for spec in INTELLIGENCE_DOMAINS
        ]

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: IntelligenceCoordinator | None = None


def get_intelligence_coordinator() -> IntelligenceCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = IntelligenceCoordinator()
    return _coordinator


def reset_intelligence_coordinator() -> None:
    global _coordinator
    _coordinator = None
