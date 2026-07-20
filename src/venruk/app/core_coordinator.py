"""ENG-0000 — Platform Core Coordinator facade."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.app.deployment_profile import DeploymentProfile
from venruk.app.scan_service import ScanService
from venruk.app.workspace_service import WorkspaceService
from venruk.contracts.snapshot import SnapshotStore
from venruk.governance.registry import PolicyRegistry, get_policy_registry
from venruk.intelligence.memory_factory import create_engineering_memory_store
from venruk.platform.eng_capability_registry import (
    EngCapabilityRegistry,
    get_eng_capability_registry,
)
from venruk.platform.event_spine import EventSpineRouter, get_event_spine_router
from venruk.plugins.platform_registry import (
    PlatformPluginRegistry,
    get_platform_plugin_registry,
)
from venruk.scanners.registry import ScannerRegistry, get_scanner_registry

if TYPE_CHECKING:
    from venruk.experience.coordinator import ExperienceCoordinator
    from venruk.experience.result import ExperienceComposeResult
    from venruk.intelligence.coordinator import IntelligenceCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.platform.tier_gate import TenantConfig
    from venruk.presentation.result import PresentationRenderResult
    from venruk.engineering_os.result import CommandDispatchResult, CapabilityInvokeResult
    from venruk.enterprise.result import EnterpriseOperationResult, LicenseCheckResult, PortfolioViewResult
    from venruk.reasoning.coordinator import ReasoningCoordinator
    from venruk.reasoning.result import ReasoningResult
    from venruk.trust.identity import IdentityContext
    from venruk.workspace.models import EngineeringWorkspace


class PlatformCoreCoordinator:
    """
    Single entry point for Platform Core operations (ENG-0000).

    Delegates to existing services — does not replace FaceService or pipeline.
    """

    def __init__(
        self,
        *,
        profile: DeploymentProfile | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
    ) -> None:
        self._profile = profile
        self._capability_registry = capability_registry or get_eng_capability_registry()
        self._scan_service = ScanService()
        self._workspace_service = WorkspaceService(profile=profile)
        self._event_spine = get_event_spine_router()
        self._plugin_registry = get_platform_plugin_registry()
        self._scanner_registry = get_scanner_registry()
        self._policy_registry = get_policy_registry()
        self._register_platform_core_capabilities()

    def _register_platform_core_capabilities(self) -> None:
        from dataclasses import replace

        updates = {
            "ENG-0000": ("venruk.app.core_coordinator", "partial"),
            "ENG-0004": ("venruk.platform.engineering_memory_service", "partial"),
            "ENG-0006": ("venruk.platform.event_spine", "partial"),
            "ENG-0007": ("venruk.contracts.platform_core", "partial"),
            "ENG-0008": ("venruk.platform.eng_capability_registry", "partial"),
            "ENG-0009": ("venruk.plugins.platform_registry", "partial"),
            "ENG-0010": ("venruk.scanners.registry", "partial"),
            "ENG-0011": ("venruk.governance", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._capability_registry.get(eng_id)
            self._capability_registry.register(replace(rec, module=module, status=status))

    @property
    def capability_registry(self) -> EngCapabilityRegistry:
        return self._capability_registry

    @property
    def scan_service(self) -> ScanService:
        return self._scan_service

    @property
    def workspace_service(self) -> WorkspaceService:
        return self._workspace_service

    @property
    def event_spine(self) -> EventSpineRouter:
        return self._event_spine

    @property
    def plugin_registry(self) -> PlatformPluginRegistry:
        return self._plugin_registry

    @property
    def scanner_registry(self) -> ScannerRegistry:
        return self._scanner_registry

    @property
    def policy_registry(self) -> PolicyRegistry:
        return self._policy_registry

    def snapshot_store(self, project_root: Path | str) -> SnapshotStore:
        return SnapshotStore(project_root)

    def engineering_memory_store(
        self,
        project_root: Path | str,
        *,
        tenant_id: str = "default",
    ):
        return create_engineering_memory_store(project_root, tenant_id=tenant_id)

    def resolve_capability(self, eng_id: str) -> str:
        return self._capability_registry.resolve_module(eng_id)

    @property
    def foundation(self):
        from venruk.foundation.coordinator import get_foundation_coordinator

        return get_foundation_coordinator()

    def build_workspace(
        self,
        project_root: Path | str,
        *,
        persist: bool = False,
        notify_runtime: bool = True,
        **kwargs: Any,
    ) -> EngineeringWorkspace:
        """Canonical workspace build seam (ENG-0000 → ENG-0003)."""
        return self._workspace_service.build(
            project_root,
            persist=persist,
            notify_runtime=notify_runtime,
            **kwargs,
        )

    def publish_face_event(self, event: Any) -> None:
        """Canonical face event publish (ENG-0000 → ENG-0006)."""
        from venruk.contracts.events import FaceEvent

        if isinstance(event, FaceEvent):
            self._event_spine.publish_face(event)

    def engineering_memory(self, project_root: Path | str) -> Any:
        from venruk.platform.engineering_memory_service import EngineeringMemoryService

        return EngineeringMemoryService(project_root)

    def record_memory_session(
        self,
        workspace: EngineeringWorkspace,
        project_root: Path | str,
        *,
        tenant_id: str = "default",
    ):
        """Canonical memory continuity seam (ENG-0000 → ENG-0004)."""
        return self.engineering_memory(project_root).record(workspace, tenant_id=tenant_id)

    @property
    def intelligence_coordinator(self) -> IntelligenceCoordinator:
        from venruk.intelligence.coordinator import get_intelligence_coordinator

        return get_intelligence_coordinator()

    def derive_intelligence(
        self,
        workspace: EngineeringWorkspace,
        *,
        project_root: Path | str | None = None,
        trend_series: dict[str, list[dict[str, Any]]] | None = None,
    ) -> IntelligenceBundle:
        """Canonical intelligence derivation seam (ENG-0000 → ENG-0100)."""
        return self.intelligence_coordinator.derive(
            workspace,
            project_root=project_root,
            trend_series=trend_series,
        )

    @property
    def reasoning_coordinator(self) -> ReasoningCoordinator:
        from venruk.reasoning.coordinator import get_reasoning_coordinator

        return get_reasoning_coordinator()

    def reason(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle | None = None,
        *,
        strategy: str | None = None,
    ) -> ReasoningResult:
        """Canonical reasoning seam (ENG-0000 → ENG-0201)."""
        return self.reasoning_coordinator.reason(
            workspace,
            intelligence,
            strategy=strategy,
        )

    @property
    def experience_coordinator(self) -> ExperienceCoordinator:
        from venruk.experience.coordinator import get_experience_coordinator

        return get_experience_coordinator()

    def compose_experience(
        self,
        workspace: EngineeringWorkspace,
        *,
        mode_id: str = "engineering",
        query: str = "",
        actor: str = "anonymous",
        intelligence: IntelligenceBundle | None = None,
        project_root: Path | str | None = None,
    ) -> ExperienceComposeResult:
        """Canonical experience seam (ENG-0000 → ENG-0300)."""
        from venruk.experience.coordinator import get_experience_coordinator

        coord = get_experience_coordinator(project_root=project_root)
        return coord.compose(
            workspace,
            mode_id=mode_id,
            query=query,
            actor=actor,
            intelligence=intelligence,
        )

    def present(
        self,
        workspace: EngineeringWorkspace,
        kind: str,
        *,
        intelligence: IntelligenceBundle | None = None,
        density: str = "standard",
        tenant: TenantConfig | None = None,
        query: str = "",
        actor: str = "anonymous",
        project_root: Path | str | None = None,
    ) -> PresentationRenderResult:
        """Canonical presentation seam (ENG-0000 → ENG-0400)."""
        from venruk.presentation.coordinator import get_presentation_coordinator
        from venruk.projections.builder import Density

        coord = get_presentation_coordinator(project_root=project_root)
        try:
            density_enum = Density(density)
        except ValueError:
            density_enum = Density.STANDARD
        return coord.render_view(
            workspace,
            kind,
            intelligence=intelligence,
            density=density_enum,
            tenant=tenant,
            query=query,
            actor=actor,
        )

    def operate(
        self,
        command: str,
        *,
        payload: dict[str, Any] | None = None,
        actor: str = "system",
        tenant_id: str = "default",
        project_root: Path | str | None = None,
    ) -> CommandDispatchResult:
        """Canonical OS seam (ENG-0000 → ENG-0700 → ENG-0712)."""
        from venruk.engineering_os.coordinator import get_engineering_os_coordinator

        coord = get_engineering_os_coordinator(project_root=project_root)
        return coord.dispatch(command, payload=payload, actor=actor, tenant_id=tenant_id)

    def invoke_os_capability(
        self,
        eng_id: str,
        *,
        tenant_id: str = "default",
        actor: str = "system",
        project_root: Path | str | None = None,
        **kwargs: Any,
    ) -> CapabilityInvokeResult:
        """Canonical capability runtime seam (ENG-0000 → ENG-0710)."""
        from venruk.engineering_os.coordinator import get_engineering_os_coordinator

        coord = get_engineering_os_coordinator(project_root=project_root)
        return coord.invoke_capability(eng_id, tenant_id=tenant_id, actor=actor, **kwargs)

    def manage_enterprise(
        self,
        operation: str,
        *,
        identity: IdentityContext,
        payload: dict[str, Any] | None = None,
        tenant: TenantConfig | None = None,
        project_root: Path | str | None = None,
    ) -> EnterpriseOperationResult:
        """Canonical enterprise seam (ENG-0000 → ENG-0800)."""
        from venruk.enterprise.coordinator import get_enterprise_coordinator

        coord = get_enterprise_coordinator(project_root=project_root)
        return coord.dispatch(operation, identity=identity, payload=payload, tenant=tenant)

    def check_enterprise_license(
        self,
        tenant: TenantConfig,
        *,
        project_root: Path | str | None = None,
    ) -> LicenseCheckResult:
        from venruk.enterprise.coordinator import get_enterprise_coordinator

        return get_enterprise_coordinator(project_root=project_root).check_license(tenant)

    def get_enterprise_portfolio(
        self,
        org_id: str,
        *,
        project_root: Path | str | None = None,
        recompute: bool = False,
    ) -> PortfolioViewResult:
        from venruk.enterprise.coordinator import get_enterprise_coordinator

        return get_enterprise_coordinator(project_root=project_root).get_portfolio(
            org_id,
            recompute=recompute,
        )


_coordinator: PlatformCoreCoordinator | None = None


def get_platform_core_coordinator(
    *,
    profile: DeploymentProfile | None = None,
) -> PlatformCoreCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = PlatformCoreCoordinator(profile=profile)
    return _coordinator


def reset_platform_core_coordinator() -> None:
    global _coordinator
    _coordinator = None
