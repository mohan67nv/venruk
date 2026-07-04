"""WorkspaceService — sole composition seam for EngineeringWorkspace (ADR-012)."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

from venruk.app.deployment_profile import DeploymentProfile
from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.platform.engineering_memory_bridge import record_workspace_session
from venruk.core.models import ScanMode
from venruk.workspace.builder import WorkspaceBuilder
from venruk.workspace.cache import get_workspace_build_cache
from venruk.workspace.models import EngineeringWorkspace
from venruk.workspace.runtime import get_runtime_registry


class WorkspaceService:
    """Build EngineeringWorkspace via the intelligence runtime orchestrator."""

    def __init__(self, profile: DeploymentProfile | None = None) -> None:
        self._profile = profile

    def build(
        self,
        project_root: Path | str,
        *,
        persist: bool = False,
        notify_runtime: bool = True,
        via_orchestrator: bool = True,
        scan_mode: ScanMode = ScanMode.QUICK,
    ) -> EngineeringWorkspace:
        """
        Compose an EngineeringWorkspace.

        Production surfaces must use this method (ADR-012). When
        ``via_orchestrator`` is True (default), runs scan → store → Gen1–3
        before assembly. Benchmarks may pass ``via_orchestrator=False``.
        """
        root = Path(project_root).resolve()
        use_cache = via_orchestrator and not persist
        cache = get_workspace_build_cache()
        scan_mode_key = scan_mode.value if hasattr(scan_mode, "value") else str(scan_mode)

        if use_cache:
            cached = cache.get(root, scan_mode=scan_mode_key)
            if cached is not None:
                return cached

        if via_orchestrator:
            orchestrator = IntelligenceRuntimeOrchestrator(
                root,
                profile=self._profile,
            )
            run = orchestrator.run(scan=True, persist=persist, scan_mode=scan_mode)
            workspace = WorkspaceBuilder().from_run_result(run, project_root=root)
        else:
            workspace = WorkspaceBuilder().from_pipeline(root, persist=persist)

        if notify_runtime:
            get_runtime_registry().notify_workspace_created(workspace)

        record_workspace_session(workspace, root)

        if use_cache:
            cache.set(root, workspace, scan_mode=scan_mode_key)
        elif persist:
            cache.invalidate(root)
        return workspace

    def build_from_run(
        self,
        run_result: Any,
        *,
        project_root: Path | str | None = None,
        notify_runtime: bool = True,
    ) -> EngineeringWorkspace:
        """Assemble workspace from an existing orchestrator run."""
        root = Path(project_root).resolve() if project_root else None
        workspace = WorkspaceBuilder().from_run_result(run_result, project_root=root)
        if notify_runtime:
            get_runtime_registry().notify_workspace_created(workspace)
        if root is not None:
            record_workspace_session(workspace, root)
        return workspace


def build_workspace(
    project_root: Path | str,
    *,
    persist: bool = False,
    notify_runtime: bool = True,
    via_orchestrator: bool = True,
    scan_mode: ScanMode = ScanMode.QUICK,
) -> EngineeringWorkspace:
    """Module-level helper — preferred over deprecated ``create_workspace()``."""
    return WorkspaceService().build(
        project_root,
        persist=persist,
        notify_runtime=notify_runtime,
        via_orchestrator=via_orchestrator,
        scan_mode=scan_mode,
    )


def warn_deprecated_create_workspace() -> None:
    warnings.warn(
        "create_workspace() bypasses WorkspaceService; use WorkspaceService.build() "
        "or build_workspace() in production surfaces.",
        DeprecationWarning,
        stacklevel=3,
    )
