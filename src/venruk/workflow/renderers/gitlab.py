"""GitLab merge request renderer."""
from __future__ import annotations

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.renderers.markdown import MarkdownRenderer


class GitLabMRRenderer:
    target = RenderTarget.GITLAB_MR

    def render(self, review: Review, **kwargs) -> str:
        md = MarkdownRenderer().render(review)
        return "<!-- venruk-review -->\n" + md
