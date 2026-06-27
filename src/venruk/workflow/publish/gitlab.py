"""GitLab merge request publisher — full MR parity (Wave D)."""
from __future__ import annotations

import os

from venruk.integrations.http_client import HttpPublisherClient
from venruk.workflow.models import Review
from venruk.workflow.publish.base import PublishResult
from venruk.workflow.renderers.gitlab import GitLabMRRenderer


class GitLabReviewPublisher:
    """Publish canonical Review objects to GitLab merge requests."""

    def __init__(self) -> None:
        self._http = HttpPublisherClient()

    def publish_mr_comment(
        self,
        review: Review,
        *,
        project_id: str,
        mr_iid: int,
        token: str | None = None,
        gitlab_url: str = "https://gitlab.com",
        publish_status: bool = True,
    ) -> PublishResult:
        body = GitLabMRRenderer().render(review)
        api_token = token or os.getenv("GITLAB_TOKEN", "")
        if not api_token:
            return PublishResult(
                target="gitlab_mr",
                posted=False,
                error="GITLAB_TOKEN not set",
                payload_preview=body[:200],
            )
        base = gitlab_url.rstrip("/")
        url = f"{base}/api/v4/projects/{project_id}/merge_requests/{mr_iid}/notes"
        resp = self._http.request(
            "POST",
            url,
            headers={"PRIVATE-TOKEN": api_token, "Content-Type": "application/json"},
            json_body={"body": body},
        )
        if publish_status and resp.ok:
            self.publish_pipeline_status(
                review, project_id=project_id, mr_iid=mr_iid, token=api_token, gitlab_url=base
            )
        return PublishResult(
            target="gitlab_mr",
            posted=resp.ok,
            error=resp.error,
            payload_preview=body[:200],
        )

    def build_pipeline_status(self, review: Review) -> dict:
        status = {
            "pass": "success",
            "warn": "success",
            "approval_required": "failed",
            "block": "failed",
        }[review.status.value]
        return {
            "state": status,
            "name": "venruk-review",
            "target_url": f"venruk://review/{review.review_id}",
            "description": f"Venruk review {review.status.value}",
        }

    def publish_pipeline_status(
        self,
        review: Review,
        *,
        project_id: str,
        mr_iid: int,
        token: str,
        gitlab_url: str = "https://gitlab.com",
    ) -> PublishResult:
        status = self.build_pipeline_status(review)
        url = (
            f"{gitlab_url.rstrip('/')}/api/v4/projects/{project_id}/"
            f"merge_requests/{mr_iid}/approvals"
        )
        resp = self._http.request(
            "POST",
            url,
            headers={"PRIVATE-TOKEN": token, "Content-Type": "application/json"},
            json_body=status,
        )
        return PublishResult(
            target="gitlab_status",
            posted=resp.ok,
            error=resp.error,
            payload_preview=str(status)[:200],
        )
