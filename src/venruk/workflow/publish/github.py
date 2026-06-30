"""GitHub workflow publisher — posts reviews without bypassing Review objects."""
from __future__ import annotations

import json
import os
from typing import Any

from venruk.integrations.http_client import HttpPublisherClient
from venruk.workflow.models import Review
from venruk.workflow.publish.base import PublishResult
from venruk.workflow.renderers.github import GitHubCheckRenderer, GitHubPRRenderer


class GitHubReviewPublisher:
    """Publish canonical Review objects to GitHub PR comments and checks."""

    def __init__(self, *, client: HttpPublisherClient | None = None) -> None:
        self._http = client or HttpPublisherClient()

    def publish_pr_comment(
        self,
        review: Review,
        *,
        owner: str,
        repo: str,
        pr_number: int,
        token: str | None = None,
    ) -> PublishResult:
        body = GitHubPRRenderer().render(review)
        api_token = token or os.getenv("GITHUB_TOKEN", os.getenv("GH_TOKEN", ""))
        if not api_token:
            return PublishResult(
                target="github_pr",
                posted=False,
                error="GITHUB_TOKEN not set",
                payload_preview=body[:200],
            )
        url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments"
        resp = self._http.request(
            "POST",
            url,
            headers={
                "Authorization": f"Bearer {api_token}",
                "Accept": "application/vnd.github+json",
            },
            json_body={"body": body},
        )
        return PublishResult(
            target="github_pr",
            posted=resp.ok,
            error=resp.error,
            payload_preview=body[:200],
        )

    def publish_check(
        self,
        review: Review,
        *,
        owner: str,
        repo: str,
        head_sha: str,
        token: str | None = None,
        name: str = "Venruk",
    ) -> PublishResult:
        check_payload = GitHubCheckRenderer().render(
            review, head_sha=head_sha, name=name
        )
        api_token = token or os.getenv("GITHUB_TOKEN", os.getenv("GH_TOKEN", ""))
        if not api_token:
            return PublishResult(
                target="github_check",
                posted=False,
                error="GITHUB_TOKEN not set",
                payload_preview=json.dumps(check_payload)[:200],
            )
        url = f"https://api.github.com/repos/{owner}/{repo}/check-runs"
        resp = self._http.request(
            "POST",
            url,
            headers={
                "Authorization": f"Bearer {api_token}",
                "Accept": "application/vnd.github+json",
            },
            json_body=check_payload,
        )
        return PublishResult(
            target="github_check",
            posted=resp.ok,
            error=resp.error,
            payload_preview=json.dumps(check_payload)[:200],
        )

    def merge_status(self, review: Review) -> dict[str, Any]:
        """Provider-independent merge gate signal derived from Review status."""
        blocked = review.status.value == "block"
        return {
            "merge_allowed": review.status.value in ("pass", "warn"),
            "requires_approval": review.status.value == "approval_required",
            "blocked": blocked,
            "production_gate": blocked,
            "review_id": review.review_id,
            "content_hash": review.content_hash,
        }
