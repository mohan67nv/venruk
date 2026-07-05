"""ENG-0300 — Experience Coordinator facade (Sprint 4)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.experience.context_engine import EngineeringContextEngine
from venruk.experience.layout_engine import LayoutEngine
from venruk.experience.navigation import build_navigation_model
from venruk.experience.result import ExperienceComposeResult
from venruk.experience.workspace_memory import WorkspaceSessionMemory
from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    StaticModeComposition,
    WorkspaceContext,
)
from venruk.platform.intent import UserIntentClassifier
from venruk.platform.personalization import PersonalizationEngine
from venruk.platform.tier_gate import TenantConfig, TierFeatureGate
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.platform.eng_capability_registry import EngCapabilityRegistry

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace


class ExperienceCoordinator:
    """
    Orchestrates intent, context, composition, layout, and reasoning-backed decisions.

    Production surfaces SHOULD compose experience through PlatformCoreCoordinator
    which delegates here — not by calling composition engines directly.
    """

    ENG_ID = "ENG-0300"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._registry = capability_registry or core_coordinator.capability_registry
        self._root = Path(project_root or ".").resolve()
        self._intent = UserIntentClassifier()
        self._context = EngineeringContextEngine()
        self._layout = LayoutEngine()
        self._personalization = PersonalizationEngine(self._root)
        self._session_memory = WorkspaceSessionMemory(self._root)
        self._gate = TierFeatureGate()
        self._builder = ProjectionBuilder()
        self._register_experience_capabilities()

    def _register_experience_capabilities(self) -> None:
        self._registry.register_experience_capabilities()
        from dataclasses import replace

        from venruk.platform.eng_capability_catalog import EngCapabilityRecord

        updates = {
            "ENG-0300": ("venruk.experience.coordinator", "partial"),
            "ENG-0301": ("venruk.experience.context_engine", "partial"),
            "ENG-0302": ("venruk.platform.intent", "partial"),
            "ENG-0303": ("venruk.platform.composition", "partial"),
            "ENG-0304": ("venruk.platform.personalization", "partial"),
            "ENG-0305": ("venruk.platform.composition", "partial"),
            "ENG-0306": ("venruk.experience.layout_engine", "partial"),
            "ENG-0307": ("venruk.dashboard.notify_routes", "partial"),
            "ENG-0308": ("venruk.experience.workspace_memory", "partial"),
            "ENG-0309": ("venruk.experience.navigation", "partial"),
            "ENG-0310": ("venruk.experience.search", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._registry.get(eng_id)
            self._registry.register(replace(rec, module=module, status=status))

    def compose(
        self,
        workspace: EngineeringWorkspace,
        *,
        mode_id: str = "engineering",
        query: str = "",
        actor: str = "anonymous",
        tenant: TenantConfig | None = None,
        intelligence: IntelligenceBundle | None = None,
        density: Density | str = Density.STANDARD,
    ) -> ExperienceComposeResult:
        """Canonical experience compose — intent + layout + widgets + decision queue."""
        tenant = tenant or TenantConfig()
        if intelligence is None:
            intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        reasoning = self._core.reason(workspace, intelligence, strategy="roi_queue")
        eng_context = self._context.build(workspace, intelligence, reasoning)

        intent = self._intent.classify(query=query, current_mode=mode_id)
        prefs = self._personalization.get(actor, tenant.tenant_id)

        density_enum = density if isinstance(density, Density) else Density(str(density).lower())
        if prefs.preferred_density:
            try:
                density_enum = Density(prefs.preferred_density)
            except ValueError:
                pass
        effective_mode = prefs.preferred_mode or mode_id

        ctx = WorkspaceContext(
            mode_id=effective_mode,
            workspace=workspace,
            intelligence=intelligence,
            density=density_enum,
        )

        strategy = self._gate.get_composition_strategy(tenant)
        if isinstance(strategy, AdaptiveCompositionEngine):
            widgets = strategy.compose_personalized(
                ctx,
                intent_boost=intent.widget_boost,
                pinned=prefs.effective_boost(),
                dismissed=prefs.effective_suppress(),
            )
            composition_strategy = "adaptive"
        else:
            widgets = StaticModeComposition(self._builder).compose(ctx)
            composition_strategy = "static"

        widget_ids = [w.id for w in widgets]
        layout = self._layout.build_spec(
            mode_id=effective_mode,
            density=density_enum.value,
            tier=tenant.tier,
            intent_kind=intent.kind,
            widget_ids=widget_ids,
        )
        widgets = self._layout.apply(widgets, layout)

        decision_queue = tuple(d.to_dict() for d in reasoning.scored_decisions[:8])
        session = self._session_memory.save(
            workspace_id=eng_context.workspace_id,
            actor=actor,
            tenant_id=tenant.tenant_id,
            mode=effective_mode,
            intent_kind=intent.kind,
            query=query,
        )
        navigation = build_navigation_model(tenant).to_dict()

        return ExperienceComposeResult(
            mode_id=effective_mode,
            composition_strategy=composition_strategy,
            session_id=session.session_id,
            intent=intent.to_dict(),
            layout=layout,
            widget_ids=tuple(w.id for w in widgets),
            widgets=tuple(w.to_dict() for w in widgets),
            decision_queue=decision_queue,
            navigation=navigation,
            personalization=prefs.to_dict(),
            reasoning_trace_id=reasoning.trace_id,
            context_summary=eng_context.to_dict(),
        )

    def registered_experience_ids(self) -> list[str]:
        return [rec.eng_id for rec in self._registry.list_by_layer("engineering_experience")]

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: ExperienceCoordinator | None = None


def get_experience_coordinator(
    *,
    project_root: Path | str | None = None,
) -> ExperienceCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = ExperienceCoordinator(project_root=project_root)
    return _coordinator


def reset_experience_coordinator() -> None:
    global _coordinator
    _coordinator = None
