"""GitHub workflow publisher — posts reviews without bypassing Review objects."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.renderers.github import GitHubCheckRenderer, GitHubPRRenderer


@dataclass(frozen=True)
class PublishResult:
    target: str
    posted: bool
    error: str | None = None
    payload_preview: str | None = None


class GitHubReviewPublisher:
    """Publish canonical Review objects to GitHub PR comments and checks."""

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
        try:
            payload = json.dumps({"body": body}).encode()
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Authorization": f"Bearer {api_token}",
                    "Accept": "application/vnd.github+json",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
            return PublishResult(target="github_pr", posted=True, payload_preview=body[:200])
        except Exception as exc:
            return PublishResult(
                target="github_pr",
                posted=False,
                error=str(exc),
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
        try:
            payload = json.dumps(check_payload).encode()
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Authorization": f"Bearer {api_token}",
                    "Accept": "application/vnd.github+json",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
            return PublishResult(
                target="github_check",
                posted=True,
                payload_preview=json.dumps(check_payload)[:200],
            )
        except Exception as exc:
            return PublishResult(
                target="github_check",
                posted=False,
                error=str(exc),
                payload_preview=json.dumps(check_payload)[:200],
            )

    def merge_status(self, review: Review) -> dict[str, Any]:
        """Provider-independent merge gate signal derived from Review status."""
        return {
            "merge_allowed": review.status.value in ("pass", "warn"),
            "requires_approval": review.status.value == "approval_required",
            "blocked": review.status.value == "block",
            "review_id": review.review_id,
            "content_hash": review.content_hash,
        }
