"""IDE review renderer — structured diagnostics for editor integrations."""
from __future__ import annotations

from typing import Any

from venruk.workflow.models import RenderTarget, Review


class IDERenderer:
    target = RenderTarget.IDE

    def render(self, review: Review, **kwargs) -> dict[str, Any]:
        diagnostics: list[dict[str, Any]] = []
        for gov in review.recommendations:
            rec = gov.recommendation
            for path in rec.evidence.files or rec.affected_components:
                diagnostics.append(
                    {
                        "file": path,
                        "severity": rec.severity,
                        "title": rec.title,
                        "message": rec.evidence.explanation,
                        "recommendation_id": rec.recommendation_id,
                        "fix_available": any(
                            f.recommendation_id == rec.recommendation_id
                            for f in review.suggested_fixes
                        ),
                    }
                )
        return {
            "review_id": review.review_id,
            "status": review.status.value,
            "diagnostics": diagnostics[:100],
            "content_hash": review.content_hash,
        }
