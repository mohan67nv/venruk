"""Bitbucket renderer."""
from __future__ import annotations

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.renderers.markdown import MarkdownRenderer


class BitbucketRenderer:
    target = RenderTarget.BITBUCKET

    def render(self, review: Review, **kwargs) -> dict:
        md = MarkdownRenderer().render(review)
        return {
            "comment": {"raw": md},
            "status": review.status.value,
            "review_id": review.review_id,
        }
