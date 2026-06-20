"""Bitbucket publishing — live REST (Wave D)."""
from __future__ import annotations

from venruk.integrations.http_client import HttpPublisherClient
from venruk.workflow.models import Review
from venruk.workflow.publish.base import PublishResult
from venruk.workflow.renderers.markdown import MarkdownRenderer


class BitbucketReviewPublisher:
    """Bitbucket PR comment / build status via REST."""

    def __init__(self, *, client: HttpPublisherClient | None = None) -> None:
        self._http = client or HttpPublisherClient()

    def build_pr_comment(self, review: Review) -> dict:
        md = MarkdownRenderer().render(review)
        return {"content": {"raw": md}}

    def build_build_status(self, review: Review, *, key: str = "venruk") -> dict:
        state = {
            "pass": "SUCCESSFUL",
            "warn": "SUCCESSFUL",
            "approval_required": "FAILED",
            "block": "FAILED",
        }[review.status.value]
        return {
            "state": state,
            "key": key,
            "name": "Venruk Review",
            "url": f"venruk://review/{review.review_id}",
            "description": f"Review {review.status.value}",
        }

    def publish_pr_comment(
        self,
        review: Review,
        *,
        workspace: str,
        repo_slug: str,
        pull_request_id: int,
        token: str | None = None,
    ) -> PublishResult:
        payload = self.build_pr_comment(review)
        if not token:
            return PublishResult(
                target="bitbucket",
                posted=False,
                error="Bitbucket token not configured",
                payload_preview=str(payload)[:200],
            )
        url = (
            f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repo_slug}/"
            f"pullrequests/{pull_request_id}/comments"
        )
        resp = self._http.request(
            "POST",
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json_body=payload,
        )
        commit = review.content_hash[:12]
        status_url = (
            f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repo_slug}/"
            f"commit/{commit}/statuses/build"
        )
        self._http.request(
            "POST",
            status_url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json_body=self.build_build_status(review),
        )
        return PublishResult(
            target="bitbucket",
            posted=resp.ok,
            error=resp.error,
            payload_preview=str(payload)[:200],
        )
