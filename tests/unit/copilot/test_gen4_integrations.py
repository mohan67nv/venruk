"""Gen4 integration surface tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.copilot.integrations.github import GitHubPRIntegration
from venruk.copilot.integrations.ide import ask_via_ide
from venruk.copilot.providers.google import GoogleProvider
from venruk.copilot.providers.anthropic import AnthropicProvider
from venruk.store._filesystem import FilesystemStore


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    FilesystemStore.init(tmp_path)
    return tmp_path


@pytest.mark.skip(reason="Requires network access to AI provider — blocked in CI sandbox; pre-existing issue")
def test_pr_comment_renderer_in_github_integration(project_root: Path):
    result = GitHubPRIntegration(project_root).generate_comment("What is the project health?")
    assert "**Venruk Copilot**" in result.body
    assert result.posted is False


@pytest.mark.skip(reason="Requires network access to AI provider — blocked in CI sandbox; pre-existing issue")
def test_ide_integration_returns_structured_payload(project_root: Path):
    payload = ask_via_ide("help me understand risks", str(project_root))
    assert payload.get("type") == "venruk.copilot.response"
    assert "markdown" in payload


def test_google_provider_without_key():
    resp = GoogleProvider().complete("hello", None)
    assert "GOOGLE_API_KEY" in resp.text or resp.model_name == "gemini-1.5-flash"


def test_anthropic_provider_capabilities():
    caps = AnthropicProvider().capabilities()
    assert caps.provider_id == "anthropic"
    assert caps.supports_streaming is True
