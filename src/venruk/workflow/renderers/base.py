"""Review renderer protocol and registry."""
from __future__ import annotations

from typing import Any, Protocol

from venruk.workflow.models import RenderTarget, Review


class ReviewRenderer(Protocol):
    target: RenderTarget

    def render(self, review: Review, **kwargs: Any) -> str | dict[str, Any]: ...


class RendererRegistry:
    def __init__(self) -> None:
        self._renderers: dict[RenderTarget, ReviewRenderer] = {}

    def register(self, renderer: ReviewRenderer) -> None:
        self._renderers[renderer.target] = renderer

    def get(self, target: RenderTarget) -> ReviewRenderer:
        if target not in self._renderers:
            raise KeyError(f"No renderer registered for {target.value}")
        return self._renderers[target]

    def render(self, review: Review, target: RenderTarget, **kwargs: Any) -> str | dict[str, Any]:
        return self.get(target).render(review, **kwargs)


_global_registry: RendererRegistry | None = None


def get_renderer_registry() -> RendererRegistry:
    global _global_registry
    if _global_registry is None:
        from venruk.workflow.renderers.azure_devops import AzureDevOpsRenderer
        from venruk.workflow.renderers.bitbucket import BitbucketRenderer
        from venruk.workflow.renderers.cli import CLIRenderer
        from venruk.workflow.renderers.dashboard import DashboardRenderer
        from venruk.workflow.renderers.github import GitHubPRRenderer, GitHubCheckRenderer
        from venruk.workflow.renderers.gitlab import GitLabMRRenderer
        from venruk.workflow.renderers.ide import IDERenderer
        from venruk.workflow.renderers.json_renderer import JSONRenderer
        from venruk.workflow.renderers.markdown import MarkdownRenderer
        from venruk.workflow.renderers.rest import RESTRenderer
        from venruk.workflow.renderers.sarif import SARIFReviewRenderer

        reg = RendererRegistry()
        for r in (
            MarkdownRenderer(),
            CLIRenderer(),
            JSONRenderer(),
            RESTRenderer(),
            SARIFReviewRenderer(),
            GitHubPRRenderer(),
            GitHubCheckRenderer(),
            GitLabMRRenderer(),
            AzureDevOpsRenderer(),
            BitbucketRenderer(),
            DashboardRenderer(),
            IDERenderer(),
        ):
            reg.register(r)
        _global_registry = reg
    return _global_registry


def reset_renderer_registry() -> None:
    global _global_registry
    _global_registry = None
