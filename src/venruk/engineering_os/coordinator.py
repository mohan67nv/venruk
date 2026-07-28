"""ENG-0700 — Engineering OS Coordinator facade (Sprint 6)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.engineering_os.agent_runtime import AgentRuntime
from venruk.engineering_os.capability_runtime import CapabilityRuntime, get_capability_runtime
from venruk.engineering_os.command_bus import CommandBus
from venruk.engineering_os.event_router import OSEventRouter
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.engineering_os.licensing_runtime import LicensingRuntime, LicenseViolationError
from venruk.engineering_os.operations import OperationsManager
from venruk.engineering_os.platform_runtime import PlatformRuntime
from venruk.engineering_os.upgrade_manager import UpgradeManager
from venruk.engineering_os.result import CapabilityInvokeResult, CommandDispatchResult
from venruk.platform.eng_capability_registry import EngCapabilityRegistry

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.contracts.events import FaceEvent
    from venruk.platform.outcome_contracts import OutcomeEvent
    from venruk.workspace.models import EngineeringWorkspace


class EngineeringOSCoordinator:
    """
    Top-level Engineering Operating System entry point.

    Orchestrates Command Bus, Capability Runtime, event routing, and platform health.
    Production surfaces SHOULD operate through PlatformCoreCoordinator.operate().
    """

    ENG_ID = "ENG-0700"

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

        self._flags = FeatureFlagsRuntime()
        self._licensing = LicensingRuntime()
        self._upgrade = UpgradeManager()
        self._commands = CommandBus(project_root=self._root, agent_runtime=AgentRuntime(feature_flags=self._flags))
        self._capabilities = get_capability_runtime(project_root=self._root)
        self._events = OSEventRouter(spine=core_coordinator.event_spine)
        self._platform = PlatformRuntime(project_root=self._root)
        self._operations = OperationsManager()
        self._register_os_capabilities()

    def _register_os_capabilities(self) -> None:
        from dataclasses import replace

        updates = {
            "ENG-0700": ("venruk.engineering_os.coordinator", "partial"),
            "ENG-0701": ("venruk.engineering_os.platform_runtime", "partial"),
            "ENG-0702": ("venruk.workflow.engine", "partial"),
            "ENG-0703": ("venruk.fleet.scheduler", "partial"),
            "ENG-0704": ("venruk.app.job_orchestrator", "partial"),
            "ENG-0705": ("venruk.engineering_os.agent_runtime", "partial"),
            "ENG-0706": ("venruk.fixes.autonomous", "partial"),
            "ENG-0708": ("venruk.saas.control_plane", "partial"),
            "ENG-0709": ("venruk.engineering_os.licensing_runtime", "partial"),
            "ENG-0710": ("venruk.engineering_os.capability_runtime", "partial"),
            "ENG-0711": ("venruk.plugins.loader", "partial"),
            "ENG-0712": ("venruk.engineering_os.command_bus", "partial"),
            "ENG-0713": ("venruk.engineering_os.event_router", "partial"),
            "ENG-0714": ("venruk.engineering_os.feature_flags", "partial"),
            "ENG-0715": ("venruk.engineering_os.config", "partial"),
            "ENG-0716": ("venruk.engineering_os.api_gateway", "partial"),
            "ENG-0717": ("venruk.engineering_os.cluster_runtime", "partial"),
            "ENG-0718": ("venruk.engineering_os.background", "partial"),
            "ENG-0719": ("venruk.engineering_os.operations", "partial"),
            "ENG-0721": ("venruk.engineering_os.upgrade_manager", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._registry.get(eng_id)
            self._registry.register(replace(rec, module=module, status=status))

    def dispatch(
        self,
        command: str,
        *,
        payload: dict[str, Any] | None = None,
        actor: str = "system",
        tenant_id: str = "default",
    ) -> CommandDispatchResult:
        """Canonical command seam (ENG-0712)."""
        if not self._flags.is_enabled("os_command_bus"):
            return CommandDispatchResult(
                command=command,
                status="rejected",
                audit_id="",
                error="os_command_bus feature flag is disabled",
            )
        return self._commands.dispatch(command, payload=payload, actor=actor, tenant_id=tenant_id)

    def invoke_capability(
        self,
        eng_id: str,
        *,
        tenant_id: str = "default",
        actor: str = "system",
        tier: str | None = None,
        **kwargs: Any,
    ) -> CapabilityInvokeResult:
        """Canonical capability seam (ENG-0710) with ENG-0709 licensing."""
        try:
            self._licensing.enforce(tenant_id, eng_id, tier=tier)
        except LicenseViolationError as exc:
            return CapabilityInvokeResult(
                eng_id=eng_id,
                status="forbidden",
                module="venruk.engineering_os.licensing_runtime",
                capability_status="partial",
                result={"error": str(exc)},
            )
        return self._capabilities.invoke(eng_id, tenant_id=tenant_id, actor=actor, **kwargs)

    def route_face_event(self, event: FaceEvent) -> dict[str, Any]:
        return self._events.route_face(event).to_dict()

    def route_outcome_event(self, event: OutcomeEvent) -> dict[str, Any]:
        return self._events.route_outcome(event).to_dict()

    def startup(self) -> dict[str, Any]:
        return self._platform.startup()

    def health(self) -> dict[str, Any]:
        _code, readiness = self._platform.readiness()
        return {
            "liveness": self._platform.liveness(),
            "readiness": readiness,
            "operations": self._operations.health_snapshot(),
            "event_routes": self._events.unified_buses(),
            "feature_flags": self._flags.snapshot(),
            "commands": list(self._commands.registered_commands()),
            "schema": "engineering_os_health/1.0",
        }

    def feature_flags(self) -> dict[str, Any]:
        return self._flags.snapshot()

    @property
    def command_bus(self) -> CommandBus:
        return self._commands

    @property
    def capability_runtime(self) -> CapabilityRuntime:
        return self._capabilities

    @property
    def event_router(self) -> OSEventRouter:
        return self._events

    @property
    def licensing_runtime(self) -> LicensingRuntime:
        return self._licensing

    @property
    def upgrade_manager(self) -> UpgradeManager:
        return self._upgrade

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: EngineeringOSCoordinator | None = None


def get_engineering_os_coordinator(
    *,
    project_root: Path | str | None = None,
) -> EngineeringOSCoordinator:
    global _coordinator
    if _coordinator is None or project_root is not None:
        _coordinator = EngineeringOSCoordinator(project_root=project_root)
    return _coordinator


def reset_engineering_os_coordinator() -> None:
    global _coordinator
    _coordinator = None
    from venruk.engineering_os.capability_runtime import reset_capability_runtime

    reset_capability_runtime()
