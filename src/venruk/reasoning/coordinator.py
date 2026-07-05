"""ENG-0201 — Reasoning Coordinator facade (Sprint 3)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.platform.eng_capability_registry import EngCapabilityRegistry
from venruk.reasoning.result import ReasoningResult
from venruk.reasoning.runtime import ReasoningRuntime

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace


class ReasoningCoordinator:
    """
    Single entry point for finding-level reasoning (ENG-0201).

    Production surfaces SHOULD route reasoning through PlatformCoreCoordinator
    which delegates here — not by calling engines directly.
    """

    ENG_ID = "ENG-0201"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
        runtime: ReasoningRuntime | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._registry = capability_registry or core_coordinator.capability_registry
        self._runtime = runtime or ReasoningRuntime()
        self._register_reasoning_capabilities()

    def _register_reasoning_capabilities(self) -> None:
        """Bind ENG-0201…0213 metadata into ENG-0008 registry."""
        self._registry.register_reasoning_capabilities()
        from dataclasses import replace

        from venruk.platform.eng_capability_catalog import EngCapabilityRecord

        updates = {
            "ENG-0200": ("venruk.reasoning", "partial"),
            "ENG-0201": ("venruk.reasoning.coordinator", "partial"),
            "ENG-0202": ("venruk.reasoning.strategy_registry", "partial"),
            "ENG-0204": ("venruk.reasoning.decision_intelligence", "partial"),
            "ENG-0205": ("venruk.reasoning.reasoning_graph", "partial"),
            "ENG-0206": ("venruk.reasoning.comparative_decision", "partial"),
            "ENG-0207": ("venruk.reasoning.prediction_engine", "partial"),
            "ENG-0208": ("venruk.reasoning.scenario_engine", "partial"),
            "ENG-0209": ("venruk.reasoning.recommendation_engine", "partial"),
            "ENG-0210": ("venruk.reasoning.explainability", "partial"),
            "ENG-0211": ("venruk.reasoning.governance", "partial"),
            "ENG-0212": ("venruk.reasoning.observability", "partial"),
            "ENG-0213": ("venruk.reasoning.runtime", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._registry.get(eng_id)
            self._registry.register(
                replace(rec, module=module, status=status),
            )

    def reason(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle | None = None,
        *,
        strategy: str | None = None,
    ) -> ReasoningResult:
        """Canonical reasoning entry — comparative, ROI, forecast, scenarios."""
        if intelligence is None:
            intelligence = self._core.derive_intelligence(workspace)
        return self._runtime.execute(workspace, intelligence, strategy=strategy)

    def list_strategies(self) -> list[dict[str, Any]]:
        return [s.to_dict() for s in self._runtime.list_strategies()]

    def registered_reasoning_ids(self) -> list[str]:
        return [rec.eng_id for rec in self._registry.list_by_layer("engineering_reasoning")]

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core

    @property
    def runtime(self) -> ReasoningRuntime:
        return self._runtime


_coordinator: ReasoningCoordinator | None = None


def get_reasoning_coordinator() -> ReasoningCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = ReasoningCoordinator()
    return _coordinator


def reset_reasoning_coordinator() -> None:
    global _coordinator
    _coordinator = None
