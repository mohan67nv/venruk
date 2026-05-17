"""Face S5 Batch A — catalog widget projection tests."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import StaticModeComposition, WorkspaceContext
from venruk.projections.batch_a import (
    BATCH_A_ENGINEERING_ORDER,
    BATCH_A_SECURITY_ORDER,
    CATALOG_WIDGET_SLUGS,
)
from venruk.projections.builder import Density, ProjectionBuilder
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


def test_batch_a_catalog_has_eighteen_widgets() -> None:
    engineering = {CATALOG_WIDGET_SLUGS[name] for name in BATCH_A_ENGINEERING_ORDER}
    security = {CATALOG_WIDGET_SLUGS[name] for name in BATCH_A_SECURITY_ORDER}
    assert len(engineering) == 10
    assert len(security) == 8
    assert len(engineering | security) == 18


def test_engineering_projection_emits_catalog_slugs(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    ids = {w.id for w in view.widgets}
    assert "engineering-brief" in ids
    assert "decision-queue" in ids
    assert "risk-delta" in ids
    assert "indicator-strip" in ids
    assert len(view.widgets) == 10


def test_security_projection_emits_catalog_slugs(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.SECURITY)
    ids = {w.id for w in view.widgets}
    assert "security-brief" in ids
    assert "security-reachability" in ids
    assert "compliance" in ids
    assert len(view.widgets) == 8


def test_composition_selects_all_batch_a_engineering_widgets(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    composition = StaticModeComposition()
    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=Density.FORENSIC,
    )
    selected = composition.compose(ctx)
    assert len(selected) == 10
    assert [w.id for w in selected] == [CATALOG_WIDGET_SLUGS[name] for name in BATCH_A_ENGINEERING_ORDER]


def test_face_service_engineering_view_has_hero_widgets(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    widget_ids = [w["id"] for w in view["widgets"]]
    assert widget_ids[:4] == [
        "engineering-brief",
        "decision-queue",
        "risk-delta",
        "indicator-strip",
    ]
    assert "dto_type" in view["widgets"][0]


def test_widget_dto_includes_widget_id(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    widget = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING).widgets[0]
    payload = widget.to_dict()
    assert payload["widget_id"] == "engineering-brief"
    assert payload["type"] == "engineering-brief"


def test_recommendation_titles_are_human_readable_not_repr(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    if not ws.recommendations:
        pytest.skip("fixture produced no recommendations")
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    list_widget = next(w for w in view.widgets if w.id == "recommendation-list")
    for item in list_widget.data["items"]:
        title = item["title"]
        assert "GovernedRecommendation(" not in title
        assert "SpecialistRecommendation(" not in title
        assert len(title) < 200
