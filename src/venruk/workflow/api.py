"""Developer Workflow Integration Platform — stable public API (P5-5)."""
from __future__ import annotations

from typing import Any

from venruk.core.models import ScanResult
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.platform import PlatformResult
from venruk.workflow.engine import ReviewEngine
from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.publish.github import GitHubReviewPublisher, PublishResult
from venruk.workflow.renderers.base import get_renderer_registry


def create_review(
    scan_result: ScanResult,
    governance_result: PlatformResult,
    *,
    repo_id: str | None = None,
) -> Review:
    """Create a canonical Review from scan + governed intelligence."""
    return ReviewEngine().create_review(scan_result, governance_result, repo_id=repo_id)


def render_review(
    review: Review,
    target: RenderTarget,
    **kwargs: Any,
) -> str | dict[str, Any]:
    """Render a Review for a workflow target. Never bypasses Review objects."""
    return get_renderer_registry().render(review, target, **kwargs)


def publish_review(
    review: Review,
    target: RenderTarget,
    **kwargs: Any,
) -> PublishResult | dict[str, Any]:
    """Publish a Review to an external workflow provider."""
    if target == RenderTarget.GITHUB_PR:
        publisher = GitHubReviewPublisher()
        return publisher.publish_pr_comment(
            review,
            owner=kwargs["owner"],
            repo=kwargs["repo"],
            pr_number=kwargs["pr_number"],
            token=kwargs.get("token"),
        )
    if target == RenderTarget.GITHUB_CHECK:
        publisher = GitHubReviewPublisher()
        return publisher.publish_check(
            review,
            owner=kwargs["owner"],
            repo=kwargs["repo"],
            head_sha=kwargs["head_sha"],
            token=kwargs.get("token"),
            name=kwargs.get("name", "Venruk"),
        )
    raise ValueError(f"Publish not supported for target {target.value}")


def export_sarif(review: Review) -> str:
    return render_review(review, RenderTarget.SARIF)  # type: ignore[return-value]


def export_markdown(review: Review) -> str:
    return render_review(review, RenderTarget.MARKDOWN)  # type: ignore[return-value]


def export_json(review: Review) -> str:
    return render_review(review, RenderTarget.JSON)  # type: ignore[return-value]


def create_review_from_governance_payload(
    scan_result: ScanResult,
    payload: GovernanceAnalysisPayload,
    *,
    repo_id: str | None = None,
    scan_id: str | None = None,
) -> Review:
    """Helper for tests — wrap a governance payload in a PlatformResult."""
    from venruk.platform import PlatformResult

    sid = scan_id or scan_result.scan_id or "test-scan"
    rid = repo_id or scan_result.project_name or "test-repo"
    platform_result = PlatformResult(
        scan_id=sid,
        repo_id=rid,
        payload=payload,
    )
    return create_review(scan_result, platform_result, repo_id=rid)
