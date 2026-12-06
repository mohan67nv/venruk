"""GitHub App foundation — webhook-driven review publishing (Wave C)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.app.workspace_service import WorkspaceService
from venruk.integrations.github_app.auth import GitHubAppAuth
from venruk.platform.entitlements import EntitlementError, assert_github_app_allowed
from venruk.workflow import RenderTarget, publish_review
from venruk.workflow.models import Review
from venruk.workflow.publish.github import GitHubReviewPublisher


@dataclass(frozen=True)
class GitHubAppConfig:
    app_id: str = ""
    webhook_secret: str = ""
    private_key_path: str = ""


@dataclass(frozen=True)
class GitHubWebhookResult:
    event: str
    action: str
    published: bool
    check_published: bool
    review_id: str | None
    error: str | None = None


class GitHubAppHandler:
    """
    Process GitHub App webhook events and publish Review objects.

    Composition: Workspace → Review → GitHub publisher. No scanner calls.
    """

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def resolve_token(
        self,
        *,
        token: str | None = None,
        installation_id: int | None = None,
    ) -> str | None:
        if token:
            return token
        if installation_id:
            auth = GitHubAppAuth()
            if auth.configured:
                return auth.create_installation_token(installation_id).token
        return None

    def handle_pull_request(
        self,
        payload: dict[str, Any],
        *,
        token: str | None = None,
        installation_id: int | None = None,
        publish_comment: bool = True,
        publish_check: bool = True,
        billing_tier: str = "pro",
    ) -> GitHubWebhookResult:
        action = payload.get("action", "")
        try:
            assert_github_app_allowed(billing_tier)
        except EntitlementError as exc:
            return GitHubWebhookResult(
                event="pull_request",
                action=action,
                published=False,
                check_published=False,
                review_id=None,
                error=exc.detail,
            )
        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})
        owner = repo.get("owner", {}).get("login", "")
        repo_name = repo.get("name", "")
        pr_number = pr.get("number", 0)
        head_sha = pr.get("head", {}).get("sha", "")

        if action not in ("opened", "synchronize", "reopened"):
            return GitHubWebhookResult(
                event="pull_request",
                action=action,
                published=False,
                check_published=False,
                review_id=None,
                error=f"Skipped action: {action}",
            )

        workspace = WorkspaceService().build(self._root, persist=False, notify_runtime=False)
        review = workspace.review
        if review is None:
            return GitHubWebhookResult(
                event="pull_request",
                action=action,
                published=False,
                check_published=False,
                review_id=None,
                error="No review in workspace",
            )

        comment_ok = False
        check_ok = False
        err: str | None = None

        api_token = self.resolve_token(
            token=token,
            installation_id=installation_id or payload.get("installation", {}).get("id"),
        )

        publisher = GitHubReviewPublisher()
        if publish_comment and owner and repo_name and pr_number:
            result = publisher.publish_pr_comment(
                review, owner=owner, repo=repo_name, pr_number=pr_number, token=api_token
            )
            comment_ok = result.posted
            err = result.error

        if publish_check and owner and repo_name and head_sha:
            check = publisher.publish_check(
                review, owner=owner, repo=repo_name, head_sha=head_sha, token=api_token
            )
            check_ok = check.posted
            if check.error and not err:
                err = check.error

        return GitHubWebhookResult(
            event="pull_request",
            action=action,
            published=comment_ok,
            check_published=check_ok,
            review_id=review.review_id,
            error=err,
        )

    def publish_review_e2e(
        self,
        review: Review,
        *,
        owner: str,
        repo: str,
        pr_number: int,
        head_sha: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """End-to-end GitHub Checks + PR comment from Review."""
        comment = publish_review(
            review,
            RenderTarget.GITHUB_PR,
            owner=owner,
            repo=repo,
            pr_number=pr_number,
            token=token,
        )
        check = publish_review(
            review,
            RenderTarget.GITHUB_CHECK,
            owner=owner,
            repo=repo,
            head_sha=head_sha,
            token=token,
        )
        merge = GitHubReviewPublisher().merge_status(review)
        return {
            "comment": {"posted": comment.posted, "error": comment.error},
            "check": {"posted": check.posted, "error": check.error},
            "merge_status": merge,
            "review_id": review.review_id,
        }
