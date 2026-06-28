"""Deprecated — dashboard building moved to projections plane."""
from __future__ import annotations

import warnings
from typing import Any

from venruk.app.face_service import FaceService
from venruk.intelligence.services.bundle import derive_intelligence
from venruk.projections.builder import ProjectionBuilder
from venruk.projections.models import DashboardKind, ViewKind
from venruk.workspace.models import EngineeringWorkspace


def build_dashboard_models(**kwargs: Any) -> tuple[Any, ...]:
    warnings.warn(
        "build_dashboard_models() moved to projections.ProjectionBuilder",
        DeprecationWarning,
        stacklevel=2,
    )
    return ()


def render_dashboard(workspace: EngineeringWorkspace, kind: DashboardKind) -> dict[str, Any]:
    """Render view via ProjectionBuilder — workspace has no embedded dashboards."""
    return FaceService().render_view(workspace, kind, intelligence=derive_intelligence(workspace))
