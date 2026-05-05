"""Suggested fix framework — deterministic patches only."""
from __future__ import annotations

from venruk.governance.models import GovernedRecommendation
from venruk.platform import generate_id
from venruk.workflow.models import SuggestedFix


def build_suggested_fixes(
    recommendations: tuple[GovernedRecommendation, ...],
) -> tuple[SuggestedFix, ...]:
    fixes: list[SuggestedFix] = []
    for gov in recommendations:
        rec = gov.recommendation
        remediation = rec.evidence.remediation
        if not remediation.strip():
            continue
        fix_id = generate_id("fix", rec.recommendation_id, rec.finding_id)
        fixes.append(
            SuggestedFix(
                fix_id=fix_id,
                title=f"Fix: {rec.title}",
                description=remediation,
                affected_files=rec.evidence.files or rec.affected_components,
                patch_hint=remediation[:500],
                confidence=rec.evidence.confidence,
                recommendation_id=rec.recommendation_id,
                finding_id=rec.finding_id,
                deterministic=True,
            )
        )
    return tuple(fixes)
