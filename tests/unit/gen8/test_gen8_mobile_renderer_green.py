"""Sprint 10+ Gen8 — Mobile Renderer (ENG-0417), flag-gated: gen8_mobile_renderer."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.presentation.renderers.mobile import (
    MobileRenderer,
    MobileRendererError,
    reset_mobile_renderer,
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_mobile_renderer()
    yield
    reset_mobile_renderer()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN8_MOBILE_RENDERER", "true")
    return FeatureFlagsRuntime()


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture
def sample_view() -> dict:
    widgets = [
        {"widget_type": "kpi", "id": f"kpi-{i}", "title": f"Metric {i}", "value": i}
        for i in range(8)
    ]
    widgets.append({"widget_type": "risk", "id": "critical", "title": "Critical", "count": 2})
    return {"kind": "engineering", "title": "Engineering Health", "widgets": widgets}


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen8_mobile_renderer") is False


def test_disabled_blocks(project_root: Path, sample_view) -> None:
    renderer = MobileRenderer(project_root)
    with pytest.raises(PermissionError):
        renderer.render_view(sample_view)


def test_supported_platforms(_enabled, project_root: Path) -> None:
    renderer = MobileRenderer(project_root, flags=_enabled)
    assert renderer.supported_platforms() == ["ios", "android", "pwa"]


def test_render_view_caps_cards_at_six(_enabled, project_root: Path, sample_view) -> None:
    renderer = MobileRenderer(project_root, flags=_enabled)
    payload = renderer.render_view(sample_view, platform="pwa")
    assert payload["schema"] == "mobile-renderer/1.0"
    assert payload["eng_id"] == "ENG-0417"
    assert payload["card_count"] == 6
    assert payload["layout"] == "single-column"
    assert payload["ui_kit"] == "pwa-stack"


def test_platform_ui_kits(_enabled, project_root: Path, sample_view) -> None:
    renderer = MobileRenderer(project_root, flags=_enabled)
    ios = renderer.render_view(sample_view, platform="ios")
    android = renderer.render_view(sample_view, platform="android")
    assert ios["ui_kit"] == "swiftui-cards"
    assert android["ui_kit"] == "compose-cards"


def test_cards_have_tap_actions(_enabled, project_root: Path, sample_view) -> None:
    renderer = MobileRenderer(project_root, flags=_enabled)
    payload = renderer.render_view(sample_view)
    assert all(c["tap_action"].startswith("venruk://widget/") for c in payload["cards"])


def test_risk_card_accent(_enabled, project_root: Path) -> None:
    view = {
        "kind": "security",
        "title": "Security",
        "widgets": [{"widget_type": "risk", "id": "r1", "title": "Critical", "count": 1}],
    }
    renderer = MobileRenderer(project_root, flags=_enabled)
    payload = renderer.render_view(view)
    assert payload["cards"][0]["accent"] == "critical"


def test_empty_view_rejected(_enabled, project_root: Path) -> None:
    renderer = MobileRenderer(project_root, flags=_enabled)
    with pytest.raises(MobileRendererError):
        renderer.render_view({})


@patch("venruk.app.face_service.FaceService")
def test_render_summary(mock_face_cls, _enabled, project_root: Path) -> None:
    mock_face = mock_face_cls.return_value
    mock_ws = MagicMock(content_hash="hash-1")
    mock_face.build.return_value = MagicMock(workspace=mock_ws, intelligence=None)
    mock_face.render_persona.return_value = {
        "kind": "engineering",
        "title": "Summary",
        "widgets": [{"widget_type": "kpi", "id": "s", "title": "Score", "value": 90}],
    }
    renderer = MobileRenderer(project_root, flags=_enabled)
    payload = renderer.render_summary(platform="ios")
    assert payload["mode"] == "summary"
    assert payload["content_hash"] == "hash-1"
    assert payload["platform"] == "ios"


@patch("venruk.app.face_service.FaceService")
def test_render_from_project(mock_face_cls, _enabled, project_root: Path) -> None:
    mock_face = mock_face_cls.return_value
    mock_ws = MagicMock(content_hash="hash-2")
    mock_face.build.return_value = MagicMock(workspace=mock_ws, intelligence=None)
    mock_face.render_view.return_value = {
        "kind": "fleet",
        "title": "Fleet",
        "widgets": [{"widget_type": "summary", "id": "f", "title": "Repos", "value": 5}],
    }
    renderer = MobileRenderer(project_root, flags=_enabled)
    payload = renderer.render_from_project("fleet", platform="android")
    assert payload["view_kind"] == "fleet"
    assert payload["platform"] == "android"


def test_eng0417_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0417")
    assert rec.module == "venruk.presentation.renderers.mobile"
    assert rec.status == "partial"
