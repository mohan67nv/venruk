"""Azure DevOps renderer."""
from __future__ import annotations

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.renderers.markdown import MarkdownRenderer


class AzureDevOpsRenderer:
    target = RenderTarget.AZURE_DEVOPS

    def render(self, review: Review, **kwargs) -> dict:
        md = MarkdownRenderer().render(review)
        return {
            "thread": {"content": md},
            "status": review.status.value,
            "review_id": review.review_id,
        }
