"""Unit tests — workflow publishers (Wave C)."""
from __future__ import annotations

import pytest

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.governance import GovernancePipeline
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.workflow import RenderTarget, create_review, get_publish_registry, publish_review
from venruk.workflow.publish.azure_devops import AzureDevOpsReviewPublisher
from venruk.workflow.publish.bitbucket import BitbucketReviewPublisher
from venruk.workflow.publish.gitlab import GitLabReviewPublisher
from venruk.workflow.publish.github import GitHubReviewPublisher
from venruk.integrations.github_app import GitHubAppHandler


@pytest.fixture
def review(tmp_path):
    root = tmp_path / "pub"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\n")
    (root / "pyproject.toml").write_text('[project]\nname = "pub"\nversion = "0.1.0"\n')
    scan = ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="pub", root_path=str(root))
    gov = GovernancePipeline().run(spec)
    return create_review(scan, gov), root


def test_publish_registry_covers_providers(review) -> None:
    rev, _ = review
    reg = get_publish_registry()
    gh = reg.publish(
        rev,
        RenderTarget.GITHUB_PR,
        owner="o",
        repo="r",
        pr_number=1,
        token=None,
    )
    assert gh.target == "github_pr"
    assert gh.posted is False
    assert "TOKEN" in (gh.error or "")

    gl = reg.publish(
        rev,
        RenderTarget.GITLAB_MR,
        project_id="1",
        mr_iid=2,
        token=None,
    )
    assert gl.target == "gitlab_mr"

    az = reg.publish(
        rev,
        RenderTarget.AZURE_DEVOPS,
        organization="org",
        project="proj",
        repository_id="repo",
        pull_request_id=3,
        token=None,
    )
    assert az.target == "azure_devops"

    bb = reg.publish(
        rev,
        RenderTarget.BITBUCKET,
        workspace="ws",
        repo_slug="repo",
        pull_request_id=4,
        token=None,
    )
    assert bb.target == "bitbucket"


def test_azure_devops_payload_architecture(review) -> None:
    rev, _ = review
    pub = AzureDevOpsReviewPublisher()
    thread = pub.build_pr_thread(rev)
    status = pub.build_status_check(rev)
    assert "comments" in thread
    assert status["state"] in ("succeeded", "succeededWithIssues", "failed")


def test_bitbucket_payload_architecture(review) -> None:
    rev, _ = review
    pub = BitbucketReviewPublisher()
    payload = pub.build_pr_comment(rev)
    assert "content" in payload


def test_gitlab_pipeline_status(review) -> None:
    rev, _ = review
    status = GitLabReviewPublisher().build_pipeline_status(rev)
    assert status["state"] in ("success", "failed")


def test_gitlab_publish_pipeline_status_url(review, monkeypatch) -> None:
    """R-B-RC1-1 — GitLab commit status must use /statuses/{sha}, not /approvals."""
    rev, _ = review
    captured: dict = {}

    def fake_request(method, url, *, headers=None, json_body=None):
        captured["method"] = method
        captured["url"] = url
        captured["json_body"] = json_body

        class Resp:
            ok = True
            error = None

        return Resp()

    pub = GitLabReviewPublisher()
    monkeypatch.setattr(pub._http, "request", fake_request)
    result = pub.publish_pipeline_status(
        rev,
        project_id="42",
        head_sha="abc123def456",
        token="test-token",
        gitlab_url="https://gitlab.example.com",
    )
    assert result.posted is True
    assert captured["method"] == "POST"
    assert captured["url"] == (
        "https://gitlab.example.com/api/v4/projects/42/statuses/abc123def456"
    )
    assert "/approvals" not in captured["url"]
    assert captured["json_body"]["name"] == "venruk-review"
    assert "description" in captured["json_body"]
    assert captured["json_body"]["state"] in ("success", "failed", "running", "pending")


def test_github_merge_status(review) -> None:
    rev, _ = review
    merge = GitHubReviewPublisher().merge_status(rev)
    assert "merge_allowed" in merge
    assert merge["review_id"] == rev.review_id


def test_github_app_handler_skips_irrelevant_actions(review) -> None:
    rev, root = review
    handler = GitHubAppHandler(root)
    result = handler.handle_pull_request({"action": "closed", "pull_request": {}, "repository": {}})
    assert result.published is False
    assert "Skipped" in (result.error or "")


def test_publish_review_delegates_to_registry(review) -> None:
    rev, _ = review
    result = publish_review(
        rev,
        RenderTarget.GITHUB_CHECK,
        owner="o",
        repo="r",
        head_sha="abc",
        token=None,
    )
    assert result.target == "github_check"
