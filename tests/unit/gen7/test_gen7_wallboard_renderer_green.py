"""Sprint 10+ Gen7 — Wallboard Renderer (ENG-0416), flag-gated: gen7_wallboard_renderer."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.presentation.renderers.wallboard import (
    WallboardRenderer,
    WallboardRendererError,
    reset_wallboard_renderer,
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_wallboard_renderer()
    yield
    reset_wallboard_renderer()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN7_WALLBOARD_RENDERER", "true")
    return FeatureFlagsRuntime()


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture
def sample_view() -> dict:
    return {
        "kind": "fleet",
        "title": "Fleet Overview",
        "widgets": [
            {"widget_type": "kpi", "title": "Repos", "value": 42},
            {"widget_type": "risk", "title": "Critical", "count": 5},
        ],
    }


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen7_wallboard_renderer") is False


def test_disabled_blocks(project_root: Path, sample_view) -> None:
    renderer = WallboardRenderer(project_root)
    with pytest.raises(PermissionError):
        renderer.render_view(sample_view)


def test_render_view_tiles(_enabled, project_root: Path, sample_view) -> None:
    renderer = WallboardRenderer(project_root, flags=_enabled)
    payload = renderer.render_view(sample_view)
    assert payload["schema"] == "wallboard-renderer/1.0"
    assert payload["eng_id"] == "ENG-0416"
    assert payload["tile_count"] == 2
    assert payload["theme"] == "high-contrast"
    assert payload["tiles"][1]["accent"] == "critical"


@patch("venruk.enterprise.portfolio.PortfolioManager")
def test_render_org_wallboard(mock_pm_cls, _enabled, project_root: Path) -> None:
    mock_pm_cls.return_value.get_view.return_value = MagicMock(
        portfolio={
            "repo_count": 10,
            "health_score": 78.5,
            "critical_count": 2,
            "stale_repos": 1,
        },
        source="materialized_store",
    )
    renderer = WallboardRenderer(project_root, flags=_enabled)
    payload = renderer.render_org("org-acme")
    assert payload["scope"] == "organization"
    assert payload["org_id"] == "org-acme"
    assert payload["tile_count"] == 4
    assert payload["tiles"][2]["accent"] == "critical"


def test_render_org_requires_org_id(_enabled, project_root: Path) -> None:
    renderer = WallboardRenderer(project_root, flags=_enabled)
    with pytest.raises(WallboardRendererError):
        renderer.render_org("  ")


@patch("venruk.app.face_service.FaceService")
def test_render_fleet(mock_face_cls, _enabled, project_root: Path) -> None:
    mock_face = mock_face_cls.return_value
    mock_ws = MagicMock(content_hash="abc123")
    mock_face.build.return_value = MagicMock(workspace=mock_ws, intelligence=None)
    mock_face.render_view.return_value = {
        "kind": "fleet",
        "title": "Fleet",
        "widgets": [{"widget_type": "kpi", "title": "Repos", "value": 5}],
    }
    renderer = WallboardRenderer(project_root, flags=_enabled)
    payload = renderer.render_fleet()
    assert payload["scope"] == "fleet"
    assert payload["content_hash"] == "abc123"


def test_eng0416_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0416")
    assert rec.module == "venruk.presentation.renderers.wallboard"
    assert rec.status == "partial"
