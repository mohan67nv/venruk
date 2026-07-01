"""Azure DevOps publishing — live REST (Wave D)."""
from __future__ import annotations

from venruk.integrations.http_client import HttpPublisherClient
from venruk.workflow.models import Review
from venruk.workflow.publish.base import PublishResult
from venruk.workflow.renderers.markdown import MarkdownRenderer


class AzureDevOpsReviewPublisher:
    """Azure DevOps PR thread / build status via REST."""

    def __init__(self, *, client: HttpPublisherClient | None = None) -> None:
        self._http = client or HttpPublisherClient()

    def build_pr_thread(self, review: Review) -> dict:
        md = MarkdownRenderer().render(review)
        return {
            "comments": [{"parentCommentId": 0, "content": md, "commentType": 1}],
            "status": 1,
        }

    def build_status_check(self, review: Review, *, genre: str = "venruk") -> dict:
        state = {
            "pass": "succeeded",
            "warn": "succeededWithIssues",
            "approval_required": "failed",
            "block": "failed",
        }[review.status.value]
        return {
            "state": state,
            "description": f"Venruk review {review.status.value}",
            "context": {"name": "Venruk", "genre": genre},
            "targetUrl": f"venruk://review/{review.review_id}",
        }

    def publish_pr_comment(
        self,
        review: Review,
        *,
        organization: str,
        project: str,
        repository_id: str,
        pull_request_id: int,
        token: str | None = None,
    ) -> PublishResult:
        thread = self.build_pr_thread(review)
        if not token:
            return PublishResult(
                target="azure_devops",
                posted=False,
                error="Azure DevOps PAT not configured",
                payload_preview=str(thread)[:200],
            )
        url = (
            f"https://dev.azure.com/{organization}/{project}/_apis/git/repositories/"
            f"{repository_id}/pullRequests/{pull_request_id}/threads?api-version=7.1"
        )
        resp = self._http.request(
            "POST",
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json_body=thread,
        )
        status = self.build_status_check(review)
        status_url = (
            f"https://dev.azure.com/{organization}/{project}/_apis/git/repositories/"
            f"{repository_id}/pullRequests/{pull_request_id}/statuses?api-version=7.1"
        )
        self._http.request(
            "POST",
            status_url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json_body=status,
        )
        return PublishResult(
            target="azure_devops",
            posted=resp.ok,
            error=resp.error,
            payload_preview=str(thread)[:200],
        )
