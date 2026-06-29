"""Executive + Security modes S6 — business language, reachability grades."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import (
    EXECUTIVE_DENSITY_LIMITS,
    SECURITY_DENSITY_LIMITS,
    SECURITY_HERO_SLUGS,
    StaticModeComposition,
    WorkspaceContext,
)
from venruk.projections.batch_a import (
    BATCH_A_SECURITY_ORDER,
    catalog_slug,
    _reachability_grade,
)
from venruk.projections.batch_b import BATCH_B_EXECUTIVE_ORDER
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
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


def test_security_hero_widget_slugs_match_catalog() -> None:
    hero_catalog = BATCH_A_SECURITY_ORDER[:3]
    assert {catalog_slug(name) for name in hero_catalog} == SECURITY_HERO_SLUGS


def test_executive_widgets_use_batch_a_slugs_not_legacy(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.EXECUTIVE)
    ids = {w.id for w in view.widgets}
    assert "cto_score" not in ids
    assert "executive-summary" in ids
    assert "executive-decisions" in ids


def test_executive_widgets_have_dto_types_and_business_language(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.EXECUTIVE)
    for widget in view.widgets:
        assert widget.data.get("dto_type"), f"Missing dto_type on {widget.id}"
    summary = next(w for w in view.widgets if w.id == "executive-summary")
    headline = str(summary.data.get("headline", ""))
    assert "CVE" not in headline.upper()
    assert "GovernedRecommendation(" not in headline


@pytest.mark.parametrize(
    ("density", "expected_max"),
    [
        (Density.SUMMARY, 4),
        (Density.STANDARD, len(BATCH_B_EXECUTIVE_ORDER)),
        (Density.FORENSIC, len(BATCH_B_EXECUTIVE_ORDER)),
    ],
)
def test_executive_density_limits_widgets(small_repo, density: Density, expected_max: int) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id="executive", workspace=ws, intelligence=intel, density=density)
    widgets = StaticModeComposition().compose(ctx)
    assert len(widgets) <= expected_max
    assert len(widgets) == EXECUTIVE_DENSITY_LIMITS[density]


@pytest.mark.parametrize(
    ("density", "expected_max"),
    [
        (Density.SUMMARY, len(SECURITY_HERO_SLUGS)),
        (Density.STANDARD, len(BATCH_A_SECURITY_ORDER)),
        (Density.FORENSIC, len(BATCH_A_SECURITY_ORDER)),
    ],
)
def test_security_density_limits_widgets(small_repo, density: Density, expected_max: int) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id="security", workspace=ws, intelligence=intel, density=density)
    widgets = StaticModeComposition().compose(ctx)
    assert len(widgets) <= expected_max
    assert len(widgets) == SECURITY_DENSITY_LIMITS[density]


def test_security_summary_is_hero_only(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(
        mode_id="security",
        workspace=ws,
        intelligence=intel,
        density=Density.SUMMARY,
    )
    widgets = StaticModeComposition().compose(ctx)
    ids = {w.id for w in widgets}
    assert ids == SECURITY_HERO_SLUGS


def test_security_reachability_includes_grade(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.SECURITY)
    reach = next(w for w in view.widgets if w.id == "security-reachability")
    assert reach.data.get("grade") in {"low", "medium", "high"}


def test_reachability_grade_thresholds() -> None:
    assert _reachability_grade({"reachable_findings": 0, "coverage_pct": 0}) == "low"
    assert _reachability_grade({"reachable_findings": 2, "coverage_pct": 10}) == "medium"
    assert _reachability_grade({"reachable_findings": 2, "coverage_pct": 60}) == "high"


def test_executive_decisions_capped_at_three(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.EXECUTIVE)
    decisions = next(w for w in view.widgets if w.id == "executive-decisions")
    assert len(decisions.data.get("items", [])) <= 3


def test_face_service_security_view_honors_density(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    summary = FaceService().render_view(
        bundle.workspace,
        ViewKind.SECURITY,
        intelligence=bundle.intelligence,
        density=Density.SUMMARY,
        use_cache=False,
    )
    standard = FaceService().render_view(
        bundle.workspace,
        ViewKind.SECURITY,
        intelligence=bundle.intelligence,
        density=Density.STANDARD,
        use_cache=False,
    )
    assert len(summary["widgets"]) < len(standard["widgets"])
