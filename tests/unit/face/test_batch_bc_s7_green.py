"""Face S7 — Batch B + C widget projections and composition."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import StaticModeComposition, WorkspaceContext
from venruk.projections.batch_b import (
    BATCH_B_EXECUTIVE_ORDER,
    BATCH_B_FLEET_ORDER,
    BATCH_B_PLATFORM_ORDER,
    BATCH_B_REPOSITORY_ORDER,
)
from venruk.projections.batch_c import BATCH_C_COMPLIANCE_ORDER, BATCH_C_TRENDS_ORDER
from venruk.projections.batch_workflow import BATCH_WORKFLOW_ORDER
from venruk.projections.widget_catalog import BATCH_D_BENCHMARKS_ORDER, catalog_slug_for
from venruk.projections.batch_a import CATALOG_WIDGET_SLUGS
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace

S7_MODES = {
    "platform": (ViewKind.PLATFORM, BATCH_B_PLATFORM_ORDER),
    "fleet": (ViewKind.FLEET, BATCH_B_FLEET_ORDER),
    "repository": (ViewKind.REPOSITORY, BATCH_B_REPOSITORY_ORDER),
    "executive": (ViewKind.EXECUTIVE, BATCH_B_EXECUTIVE_ORDER),
    "compliance": (ViewKind.COMPLIANCE, BATCH_C_COMPLIANCE_ORDER),
    "workflow": (ViewKind.WORKFLOW, BATCH_WORKFLOW_ORDER),
    "trends": (ViewKind.TRENDS, BATCH_C_TRENDS_ORDER),
    "benchmarks": (ViewKind.BENCHMARKS, BATCH_D_BENCHMARKS_ORDER),
}


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


def test_s7_catalog_slugs_count() -> None:
    assert len(CATALOG_WIDGET_SLUGS) >= 38


@pytest.mark.parametrize("mode_id", list(S7_MODES.keys()))
def test_s7_modes_emit_catalog_slugs_with_dto_types(small_repo, mode_id: str) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view_kind, order = S7_MODES[mode_id]
    view = ProjectionBuilder().build(ws, intel, view_kind)
    assert len(view.widgets) == len(order)
    expected_ids = [catalog_slug_for(name) for name in order]
    assert [w.id for w in view.widgets] == expected_ids
    for widget in view.widgets:
        assert widget.data.get("dto_type"), f"Missing dto_type on {widget.id} in {mode_id}"


@pytest.mark.parametrize("mode_id", list(S7_MODES.keys()))
def test_s7_composition_selects_full_mode_widget_set(small_repo, mode_id: str) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    _, order = S7_MODES[mode_id]
    ctx = WorkspaceContext(mode_id=mode_id, workspace=ws, intelligence=intel, density=Density.FORENSIC)
    selected = StaticModeComposition().compose(ctx)
    assert len(selected) == len(order)
    assert [w.id for w in selected] == [catalog_slug_for(name) for name in order]


def test_platform_mode_includes_fleet_health(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.PLATFORM)
    assert view.widgets[0].id == "fleet-health"


def test_repository_mode_reuses_engineering_widgets(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.REPOSITORY)
    ids = {w.id for w in view.widgets}
    assert "engineering-brief" in ids
    assert "dependency-graph" in ids
    assert "ownership" in ids


def test_face_service_all_s7_modes_routable(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    for mode_id, (view_kind, _) in S7_MODES.items():
        view = FaceService().render_view(
            bundle.workspace,
            view_kind,
            intelligence=bundle.intelligence,
            use_cache=False,
        )
        assert view["kind"] == view_kind.value
        assert len(view["widgets"]) >= 3
