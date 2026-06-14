"""Gen4 integration surface tests."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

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


@patch("venruk.copilot.integrations.github.CopilotKernel")
def test_pr_comment_renderer_in_github_integration(mock_kernel_cls, project_root: Path):
    mock_kernel = mock_kernel_cls.return_value
    mock_kernel.start_session.return_value = "sess-1"
    mock_response = MagicMock()
    mock_response.has_evidence = True
    mock_response.citation_labels = ("scan.summary",)
    mock_response.answer = "Project health looks stable."
    mock_kernel.ask.return_value = mock_response

    result = GitHubPRIntegration(project_root).generate_comment("What is the project health?")
    assert "**Venruk Copilot**" in result.body
    assert result.posted is False


@patch("venruk.copilot.integrations.ide.CopilotKernel")
def test_ide_integration_returns_structured_payload(mock_kernel_cls, project_root: Path):
    mock_kernel = mock_kernel_cls.return_value
    mock_kernel.start_session.return_value = "sess-1"
    mock_response = MagicMock()
    mock_response.has_evidence = True
    mock_response.citation_labels = ("scan.summary",)
    mock_response.answer = "Project health looks stable."
    mock_kernel.ask.return_value = mock_response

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
