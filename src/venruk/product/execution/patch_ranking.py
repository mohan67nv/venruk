"""Candidate Ranker (E3) — deterministic multi-candidate ranking.

Multi-candidate ranking is absent elsewhere in the repo (audit-verified,
program section 11). Ranking is pre-validation: generation confidence,
diff complexity, and security posture. Validation verdicts (E4) refine
the final ordering later without interface change.
"""
from __future__ import annotations

from venruk.product.execution.models import PatchCandidate

_COMPLEXITY_PENALTY = {"low": 0.0, "medium": 0.1, "high": 0.25}
_SECURITY_BONUS = {"positive": 0.1, "neutral": 0.0, "negative": -0.5}


class CandidateRanker:
    """Score and re-rank PatchCandidates (rank 1 = best)."""

    @staticmethod
    def score(candidate: PatchCandidate) -> float:
        score = candidate.generation_confidence
        score -= _COMPLEXITY_PENALTY.get(candidate.complexity, 0.25)
        score += _SECURITY_BONUS.get(candidate.security_impact, 0.0)
        return round(max(0.0, min(1.0, score)), 4)

    def rank(self, candidates: list[PatchCandidate]) -> list[PatchCandidate]:
        ordered = sorted(
            candidates,
            key=lambda c: (-self.score(c), c.patch_id),  # deterministic tie-break
        )
        return [
            PatchCandidate(
                patch_id=c.patch_id,
                fix_plan_id=c.fix_plan_id,
                rank=i + 1,
                diff=c.diff,
                complexity=c.complexity,
                performance_impact=c.performance_impact,
                architecture_impact=c.architecture_impact,
                security_impact=c.security_impact,
                generation_confidence=c.generation_confidence,
            )
            for i, c in enumerate(ordered)
        ]
