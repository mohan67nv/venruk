"""Unified workflow publish registry."""
from __future__ import annotations

from typing import Any

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.publish.azure_devops import AzureDevOpsReviewPublisher
from venruk.workflow.publish.base import PublishResult
from venruk.workflow.publish.bitbucket import BitbucketReviewPublisher
from venruk.workflow.publish.github import GitHubReviewPublisher
from venruk.workflow.publish.gitlab import GitLabReviewPublisher


class WorkflowPublishRegistry:
    def publish(self, review: Review, target: RenderTarget, **kwargs: Any) -> PublishResult:
        if target == RenderTarget.GITHUB_PR:
            return GitHubReviewPublisher().publish_pr_comment(
                review,
                owner=kwargs["owner"],
                repo=kwargs["repo"],
                pr_number=kwargs["pr_number"],
                token=kwargs.get("token"),
            )
        if target == RenderTarget.GITHUB_CHECK:
            return GitHubReviewPublisher().publish_check(
                review,
                owner=kwargs["owner"],
                repo=kwargs["repo"],
                head_sha=kwargs["head_sha"],
                token=kwargs.get("token"),
                name=kwargs.get("name", "Venruk"),
            )
        if target == RenderTarget.GITLAB_MR:
            return GitLabReviewPublisher().publish_mr_comment(
                review,
                project_id=kwargs["project_id"],
                mr_iid=kwargs["mr_iid"],
                token=kwargs.get("token"),
                gitlab_url=kwargs.get("gitlab_url", "https://gitlab.com"),
            )
        if target == RenderTarget.AZURE_DEVOPS:
            return AzureDevOpsReviewPublisher().publish_pr_comment(
                review,
                organization=kwargs["organization"],
                project=kwargs["project"],
                repository_id=kwargs["repository_id"],
                pull_request_id=kwargs["pull_request_id"],
                token=kwargs.get("token"),
            )
        if target == RenderTarget.BITBUCKET:
            return BitbucketReviewPublisher().publish_pr_comment(
                review,
                workspace=kwargs["workspace"],
                repo_slug=kwargs["repo_slug"],
                pull_request_id=kwargs["pull_request_id"],
                token=kwargs.get("token"),
            )
        raise ValueError(f"Publish not supported for {target.value}")


_global_publish: WorkflowPublishRegistry | None = None


def get_publish_registry() -> WorkflowPublishRegistry:
    global _global_publish
    if _global_publish is None:
        _global_publish = WorkflowPublishRegistry()
    return _global_publish
