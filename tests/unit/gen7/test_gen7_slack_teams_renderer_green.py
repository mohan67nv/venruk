"""Sprint 10+ Gen7 — Slack/Teams Renderer (ENG-0415), flag-gated: gen7_slack_teams_renderer."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.presentation.renderers.slack_teams import (
    SlackTeamsRenderer,
    SlackTeamsRendererError,
    reset_slack_teams_renderer,
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_slack_teams_renderer()
    yield
    reset_slack_teams_renderer()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN7_SLACK_TEAMS_RENDERER", "true")
    return FeatureFlagsRuntime()


@pytest.fixture
def sample_view() -> dict:
    return {
        "kind": "engineering",
        "title": "Engineering Health",
        "widgets": [
            {"widget_type": "kpi", "id": "score", "title": "Score", "value": 82},
            {"widget_type": "risk", "id": "critical", "title": "Critical", "count": 3},
            {"widget_type": "summary", "id": "note", "title": "Status", "value": "Stable"},
        ],
    }


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen7_slack_teams_renderer") is False


def test_disabled_blocks_render(sample_view) -> None:
    renderer = SlackTeamsRenderer()
    with pytest.raises(PermissionError):
        renderer.render_slack_blocks(sample_view)


def test_slack_blocks_shape(_enabled, sample_view) -> None:
    renderer = SlackTeamsRenderer(flags=_enabled)
    payload = renderer.render_slack_blocks(sample_view)
    assert payload["channel"] == "slack"
    assert payload["eng_id"] == "ENG-0415"
    assert payload["block_count"] >= 2
    assert payload["blocks"][0]["type"] == "header"
    section = next(b for b in payload["blocks"] if b["type"] == "section")
    assert len(section["fields"]) == 3


def test_teams_card_shape(_enabled, sample_view) -> None:
    renderer = SlackTeamsRenderer(flags=_enabled)
    payload = renderer.render_teams_card(sample_view)
    assert payload["channel"] == "teams"
    assert payload["type"] == "AdaptiveCard"
    assert len(payload["body"]) >= 4


def test_render_dispatch(_enabled, sample_view) -> None:
    renderer = SlackTeamsRenderer(flags=_enabled)
    slack = renderer.render(sample_view, channel="slack")
    teams = renderer.render(sample_view, channel="teams")
    assert slack["channel"] == "slack"
    assert teams["channel"] == "teams"


def test_empty_view_rejected(_enabled) -> None:
    renderer = SlackTeamsRenderer(flags=_enabled)
    with pytest.raises(SlackTeamsRendererError):
        renderer.render_slack_blocks({})


def test_eng0415_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0415")
    assert rec.module == "venruk.presentation.renderers.slack_teams"
    assert rec.status == "partial"
