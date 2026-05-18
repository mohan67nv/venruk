"""Face S8 — Batch D registry complete, benchmarks mode expanded."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import StaticModeComposition, WorkspaceContext
from venruk.projections.batch_d import build_benchmarks_widgets_from_projection
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.projections.widget_catalog import (
    BATCH_D_BENCHMARKS_ORDER,
    BATCH_D_WIDGETS,
    CANONICAL_65_CLASS_NAMES,
    canonical_widget_slugs,
    catalog_slug_for,
)
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace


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


def test_canonical_catalog_meets_65_widget_target() -> None:
    assert len(CANONICAL_65_CLASS_NAMES) >= 65
    slugs = canonical_widget_slugs()
    assert len(slugs) >= 65


def test_batch_d_primary_widgets_count() -> None:
    assert len(BATCH_D_WIDGETS) == 14


def test_benchmarks_mode_emits_fourteen_catalog_widgets(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.BENCHMARKS)
    assert len(view.widgets) == len(BATCH_D_BENCHMARKS_ORDER)
    assert [w.id for w in view.widgets] == [catalog_slug_for(n) for n in BATCH_D_BENCHMARKS_ORDER]


def test_benchmarks_widgets_have_dto_types(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.BENCHMARKS)
    for widget in view.widgets:
        assert widget.data.get("dto_type"), f"Missing dto_type on {widget.id}"


def test_prediction_widget_marks_unavailable_without_history(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    projection = ProjectionBuilder().build_projection(ws, intel)
    widgets = build_benchmarks_widgets_from_projection(projection, ws)
    prediction = next(w for w in widgets if w.id == "prediction")
    assert "available" in prediction.data


def test_composition_benchmarks_selects_full_batch_d_order(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id="benchmarks", workspace=ws, intelligence=intel, density=Density.FORENSIC)
    selected = StaticModeComposition().compose(ctx)
    assert len(selected) == len(BATCH_D_BENCHMARKS_ORDER)


def test_face_service_benchmarks_view_routable(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.BENCHMARKS,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    assert view["kind"] == "benchmarks"
    assert len(view["widgets"]) == 14
    assert view["widgets"][1]["id"] == "correlation"
