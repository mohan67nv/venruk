"""GitHub workflow renderers — provider-independent payloads."""
from __future__ import annotations

from typing import Any

from venruk.workflow.models import RenderTarget, Review, ReviewStatus
from venruk.workflow.renderers.markdown import MarkdownRenderer


class GitHubPRRenderer:
    """GitHub Pull Request review comment body."""

    target = RenderTarget.GITHUB_PR

    def render(self, review: Review, **kwargs) -> str:
        md = MarkdownRenderer().render(review)
        header = "<!-- venruk-review -->\n"
        return header + md


class GitHubCheckRenderer:
    """GitHub Check Run payload (provider-independent structure)."""

    target = RenderTarget.GITHUB_CHECK

    def render(self, review: Review, **kwargs: Any) -> dict[str, Any]:
        conclusion = {
            ReviewStatus.PASS: "success",
            ReviewStatus.WARN: "neutral",
            ReviewStatus.APPROVAL_REQUIRED: "neutral",
            ReviewStatus.BLOCK: "failure",
        }[review.status]
        return {
            "name": kwargs.get("name", "Venruk"),
            "head_sha": kwargs.get("head_sha", ""),
            "status": "completed",
            "conclusion": conclusion,
            "output": {
                "title": f"Venruk Review — {review.status.value}",
                "summary": (
                    f"{len(review.findings)} findings, "
                    f"{len(review.recommendations)} recommendations"
                ),
                "text": MarkdownRenderer().render(review)[:65535],
            },
            "external_id": review.review_id,
        }
