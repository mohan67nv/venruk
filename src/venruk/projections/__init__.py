"""Projection plane — View DTOs, builder, read model cache."""
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import ReadModelCache, get_read_model_cache, reset_read_model_cache
from venruk.projections.catalog import TAB_WIDGET_CATALOG, catalog_for_tab
from venruk.projections.engineering_projection import EngineeringProjection, build_engineering_projection
from venruk.projections.face_modes import FACE_MODES, get_face_mode, list_face_modes
from venruk.projections.models import DashboardKind, DashboardModel, ViewDTO, ViewKind, WidgetDTO, WidgetType
from venruk.projections.personas import PERSONA_PROFILE, PERSONA_VIEW, PersonaKind, resolve_persona
from venruk.projections.registry import ProjectionRegistry, get_projection_registry

__all__ = [
    "Density",
    "EngineeringProjection",
    "ProjectionBuilder",
    "ReadModelCache",
    "TAB_WIDGET_CATALOG",
    "catalog_for_tab",
    "FACE_MODES",
    "DashboardKind",
    "DashboardModel",
    "PERSONA_PROFILE",
    "PERSONA_VIEW",
    "PersonaKind",
    "ProjectionRegistry",
    "ViewDTO",
    "ViewKind",
    "WidgetDTO",
    "WidgetType",
    "get_projection_registry",
    "get_read_model_cache",
    "list_face_modes",
    "reset_read_model_cache",
    "build_engineering_projection",
    "resolve_persona",
]
