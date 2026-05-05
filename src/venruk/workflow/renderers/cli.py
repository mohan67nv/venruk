"""CLI review renderer."""
from __future__ import annotations

from venruk.workflow.models import RenderTarget, Review


class CLIRenderer:
    target = RenderTarget.CLI

    def render(self, review: Review, **kwargs) -> str:
        lines = [
            f"Venruk Review [{review.status.value.upper()}] — {review.repo_id}",
            f"  Review: {review.review_id}",
            f"  Findings: {len(review.findings)} | Recommendations: {len(review.recommendations)}",
            f"  Risk: {review.risk_summary.risk_classification}",
        ]
        for gov in review.recommendations[:5]:
            rec = gov.recommendation
            lines.append(f"  • [{rec.severity}] {rec.title}")
            if gov.requires_approval:
                lines.append("    ⚠ Approval required")
        return "\n".join(lines)
