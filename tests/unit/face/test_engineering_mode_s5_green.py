"""Engineering mode S5 — 4-block hero, density limits, developer DTOs."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import (
    ENGINEERING_DENSITY_LIMITS,
    StaticModeComposition,
    WorkspaceContext,
)
from venruk.projections.batch_a import BATCH_A_ENGINEERING_ORDER, catalog_slug
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace

ENGINEERING_HERO_SLUGS = frozenset(
    {
        "engineering-brief",
        "decision-queue",
        "risk-delta",
        "indicator-strip",
    }
)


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


def test_engineering_hero_widget_slugs_match_catalog() -> None:
    hero_catalog = BATCH_A_ENGINEERING_ORDER[:4]
    assert {catalog_slug(name) for name in hero_catalog} == ENGINEERING_HERO_SLUGS


@pytest.mark.parametrize(
    ("density", "expected_max"),
    [
        (Density.SUMMARY, 4),
        (Density.STANDARD, 8),
        (Density.FORENSIC, len(BATCH_A_ENGINEERING_ORDER)),
    ],
)
def test_engineering_density_limits_widgets(small_repo, density: Density, expected_max: int) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=density,
    )
    widgets = StaticModeComposition().compose(ctx)
    assert len(widgets) <= expected_max
    assert len(widgets) == ENGINEERING_DENSITY_LIMITS[density] or len(widgets) <= expected_max


def test_engineering_summary_is_hero_only(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=Density.SUMMARY,
    )
    widgets = StaticModeComposition().compose(ctx)
    ids = {w.id for w in widgets}
    assert ids.issubset(ENGINEERING_HERO_SLUGS)
    assert len(widgets) == 4


def test_engineering_standard_includes_body_widgets(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=Density.STANDARD,
    )
    widgets = StaticModeComposition().compose(ctx)
    ids = {w.id for w in widgets}
    assert ENGINEERING_HERO_SLUGS.issubset(ids)
    assert "trend-chart" in ids or len(widgets) >= 5


def test_engineering_widgets_use_batch_a_dto_types(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    for widget in view.widgets:
        assert widget.data.get("dto_type"), f"Missing dto_type on {widget.id}"


def test_decision_items_include_fix_command_for_developer(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    queue = next((w for w in view["widgets"] if w.get("id") == "decision-queue"), None)
    if not queue or not queue.get("items"):
        pytest.skip("fixture produced no recommendations")
    for item in queue["items"]:
        assert "title" in item
        assert "GovernedRecommendation(" not in str(item.get("title", ""))
        if item.get("recommendation_id") or item.get("finding_id"):
            assert item.get("command", "").startswith("venruk fix --scan")


def test_face_service_engineering_view_honors_density(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    summary = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        density=Density.SUMMARY,
        use_cache=False,
    )
    standard = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        density=Density.STANDARD,
        use_cache=False,
    )
    assert len(summary["widgets"]) <= len(standard["widgets"])
