"""Dashboard review renderer."""
from __future__ import annotations

from typing import Any

from venruk.workflow.models import RenderTarget, Review


class DashboardRenderer:
    target = RenderTarget.DASHBOARD

    def render(self, review: Review, **kwargs) -> dict[str, Any]:
        return {
            "review_id": review.review_id,
            "repo_id": review.repo_id,
            "status": review.status.value,
            "risk": review.risk_summary.to_dict(),
            "counts": {
                "findings": len(review.findings),
                "recommendations": len(review.recommendations),
                "fixes": len(review.suggested_fixes),
            },
            "related_files": list(review.related_files[:50]),
            "trust": {
                "content_hash": review.content_hash,
                "platform_version": review.platform_version.to_dict(),
                "confidence": review.confidence.score,
            },
        }
