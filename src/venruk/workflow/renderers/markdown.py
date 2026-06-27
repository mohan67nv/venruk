"""Markdown review renderer."""
from __future__ import annotations

from venruk.workflow.models import RenderTarget, Review


class MarkdownRenderer:
    target = RenderTarget.MARKDOWN

    def render(self, review: Review, **kwargs) -> str:
        lines = [
            f"# Venruk Review — {review.repo_id}",
            "",
            f"**Review ID:** `{review.review_id}`",
            f"**Scan ID:** `{review.scan_id}`",
            f"**Status:** {review.status.value}",
            f"**Risk:** {review.risk_summary.risk_classification}",
            "",
            "## Summary",
            "",
            f"- Findings: {len(review.findings)}",
            f"- Recommendations: {len(review.recommendations)}",
            f"- Blocked: {review.risk_summary.blocked_count}",
            f"- Approval required: {review.risk_summary.approval_required_count}",
            "",
        ]
        if review.recommendations:
            lines.append("## Recommendations")
            lines.append("")
            for gov in review.recommendations[:20]:
                rec = gov.recommendation
                lines.append(f"### {rec.title}")
                lines.append(f"- **Severity:** {rec.severity}")
                lines.append(f"- **Specialist:** {rec.specialist_source}")
                lines.append(f"- **Remediation:** {rec.evidence.remediation}")
                if gov.policy_results:
                    pr = gov.policy_results[0]
                    lines.append(f"- **Policy:** {pr.policy_id} → {pr.verdict.value}")
                lines.append("")
        if review.suggested_fixes:
            lines.append("## Suggested Fixes")
            lines.append("")
            for fix in review.suggested_fixes[:10]:
                lines.append(f"- **{fix.title}** ({fix.confidence:.0%} confidence)")
                lines.append(f"  - Files: {', '.join(fix.affected_files)}")
                lines.append("")
        lines.append("---")
        lines.append(f"*Trust: {review.content_hash} | {review.provenance.engine_name}*")
        return "\n".join(lines)
