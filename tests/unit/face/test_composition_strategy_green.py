"""Composition strategy tests — Face S1 green path."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import (
    FACE_MODE_IDS,
    MODE_TO_VIEW_KIND,
    StaticModeComposition,
    WorkspaceContext,
)
from venruk.projections.builder import ProjectionBuilder
from venruk.projections.face_modes import list_face_modes
from venruk.projections.models import ViewKind
from venruk.projections import reset_read_model_cache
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


def test_face_mode_registry_has_ten_modes() -> None:
    modes = list_face_modes()
    assert len(modes) == 10
    assert [m.mode_id for m in modes] == [
        "engineering",
        "executive",
        "security",
        "platform",
        "fleet",
        "repository",
        "compliance",
        "workflow",
        "trends",
        "benchmarks",
    ]


def test_benchmarks_view_kind_is_dedicated() -> None:
    assert ViewKind.BENCHMARKS.value == "benchmarks"
    assert MODE_TO_VIEW_KIND["benchmarks"] == ViewKind.BENCHMARKS
    assert MODE_TO_VIEW_KIND["trends"] == ViewKind.TRENDS
    assert MODE_TO_VIEW_KIND["benchmarks"] != MODE_TO_VIEW_KIND["trends"]


def test_static_mode_composition_wraps_projection_builder(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    composition = StaticModeComposition()

    ctx = WorkspaceContext(mode_id="engineering", workspace=ws, intelligence=intel)
    selected = composition.compose(ctx)

    full = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    assert len(selected) <= len(full.widgets)
    assert all(isinstance(w.id, str) for w in selected)


def test_compose_view_preserves_view_kind_per_mode(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    composition = StaticModeComposition()

    for mode_id in FACE_MODE_IDS:
        ctx = WorkspaceContext(mode_id=mode_id, workspace=ws, intelligence=intel)
        view = composition.compose_view(ctx)
        assert view.kind == MODE_TO_VIEW_KIND[mode_id]


def test_face_service_uses_composition_for_engineering_mode(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    assert view["kind"] == "engineering"
    assert isinstance(view["widgets"], list)


def test_policy_view_bypasses_face_composition(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.POLICY,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    assert view["kind"] == "policy"


def test_default_face_mode_is_engineering() -> None:
    from venruk.projections.face_modes import default_face_mode

    assert default_face_mode().mode_id == "engineering"
