"""Engineering Workspace — stable public API (Phase 5 Wave B)."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

from venruk.workspace.builder import WorkspaceBuilder
from venruk.workspace.dashboard import render_dashboard
from venruk.workspace.ide import IDEClient, render_for_ide
from venruk.workspace.models import DashboardKind, EngineeringWorkspace
from venruk.workspace.runtime import RuntimeSyncRegistry, get_runtime_registry


def create_workspace(
    project_root: Path | str,
    *,
    persist: bool = False,
    notify_runtime: bool = True,
    via_orchestrator: bool = False,
) -> EngineeringWorkspace:
    """
    Create an EngineeringWorkspace from composed intelligence.

    Deprecated for production surfaces — use ``WorkspaceService.build()`` (ADR-012).
    Defaults to pipeline-only composition for test/benchmark speed unless
    ``via_orchestrator=True``.
    """
    from venruk.app.workspace_service import WorkspaceService

    if via_orchestrator:
        warnings.warn(
            "Prefer WorkspaceService.build() over create_workspace(via_orchestrator=True).",
            DeprecationWarning,
            stacklevel=2,
        )
    return WorkspaceService().build(
        project_root,
        persist=persist,
        notify_runtime=notify_runtime,
        via_orchestrator=via_orchestrator,
    )


def create_workspace_from_run(
    run_result: Any,
    *,
    project_root: Path | str | None = None,
    notify_runtime: bool = True,
) -> EngineeringWorkspace:
    """Create workspace from IntelligenceRunResult."""
    root = Path(project_root).resolve() if project_root else None
    workspace = WorkspaceBuilder().from_run_result(run_result, project_root=root)
    if notify_runtime:
        get_runtime_registry().notify_workspace_created(workspace)
    return workspace


def render_dashboard_view(
    workspace: EngineeringWorkspace,
    kind: DashboardKind | str,
) -> dict[str, Any]:
    """Render a dashboard view from workspace — never queries Scanner."""
    target = kind if isinstance(kind, DashboardKind) else DashboardKind(kind)
    return render_dashboard(workspace, target)


def render_ide_view(
    workspace: EngineeringWorkspace,
    client: IDEClient | str,
) -> str | dict[str, Any]:
    """Render IDE diagnostics from workspace Review."""
    target = client if isinstance(client, IDEClient) else IDEClient(client)
    return render_for_ide(workspace, target)


def export_workspace_json(workspace: EngineeringWorkspace) -> dict[str, Any]:
    return workspace.to_dict()


def get_runtime_sync() -> RuntimeSyncRegistry:
    return get_runtime_registry()
