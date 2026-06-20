"""MRP-06 / IR S5 — Publish consolidation: burst test + copilot integration (R-B-V1-3, R-A-L-5)."""
from __future__ import annotations

import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.integrations.http_client import HttpPublisherClient
from venruk.workflow.publish.github import GitHubReviewPublisher
from venruk.workflow.publish.registry import WorkflowPublishRegistry, get_publish_registry


def test_registry_reuses_client_per_publisher_type() -> None:
    reg = WorkflowPublishRegistry()
    assert reg._gh_client is reg._gh_client
    assert reg._gh_client is not reg._gl_client


def test_shared_client_rate_accumulates() -> None:
    client = HttpPublisherClient(_min_interval_s=0.1)
    client._rate_limit()
    ts1 = client._last_request_at
    client._rate_limit()
    assert client._last_request_at >= ts1


def test_burst_twenty_publishes_use_shared_client() -> None:
    """R-B-V1-3: 20 publishes on one client accumulate rate-limit calls."""
    client = HttpPublisherClient(_min_interval_s=0.001)
    publisher = GitHubReviewPublisher(client=client)
    called = 0
    orig_rate_limit = client._rate_limit

    def counting_rate_limit():
        nonlocal called
        called += 1
        orig_rate_limit()

    object.__setattr__(client, "_rate_limit", counting_rate_limit)

    class _MockResp:
        status_code = 200

        @property
        def is_success(self) -> bool:
            return True

        def json(self) -> dict:
            return {}

    with patch("httpx.Client") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__enter__.return_value = mock_http
        mock_http.request.return_value = _MockResp()
        mock_client_cls.return_value = mock_http
        for i in range(20):
            publisher.publish_pr_comment(
                review=MagicMock(),
                owner="o",
                repo="r",
                pr_number=i + 1,
                token="test-token",
            )
    assert called == 20


def test_copilot_github_comment_only() -> None:
    """R-A-L-5: copilot posts PR comment only, no Checks API."""
    from venruk.copilot.integrations.github import GitHubPRIntegration, PRCommentResult

    stub = PRCommentResult(body="ok", has_evidence=True, citations=(), posted=True)
    with patch.object(GitHubPRIntegration, "generate_comment", return_value=stub):
        with patch.object(GitHubPRIntegration, "post_comment", return_value=stub) as post:
            result = GitHubPRIntegration(Path(".")).review_pr(
                "summary", owner="o", repo="r", pr_number=1, post=True
            )
            assert result.posted
            post.assert_called_once()


def test_registry_reset() -> None:
    import venruk.workflow.publish.registry as reg_mod
    old = reg_mod._global_publish
    reg_mod._global_publish = None
    try:
        reg1 = get_publish_registry()
        reg2 = get_publish_registry()
        assert reg1 is reg2
    finally:
        reg_mod._global_publish = old