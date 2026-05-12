"""Recommendation Engine service."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.services._helpers import top_recommendations
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class RecommendationIntelligence:
    decision_queue: dict[str, Any]
    sprint_recommendations: dict[str, Any]
    auto_fix_prioritizer: dict[str, Any]
    executive_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_queue": self.decision_queue,
            "sprint_recommendations": self.sprint_recommendations,
            "auto_fix_prioritizer": self.auto_fix_prioritizer,
            "executive_summary": self.executive_summary,
        }


def derive_recommendation_intelligence(workspace: EngineeringWorkspace) -> RecommendationIntelligence:
    actions = top_recommendations(workspace)
    review = workspace.review
    repo = workspace.repository_summary
    auto_fix = [
        a for a in actions if str(a.get("priority", "")).lower() in {"high", "critical"}
    ][:3]
    return RecommendationIntelligence(
        decision_queue={"items": actions, "count": len(workspace.recommendations)},
        sprint_recommendations={"items": actions[:3]},
        auto_fix_prioritizer={"items": auto_fix, "reserved": "wave_a"},
        executive_summary={
            "grade": repo.grade,
            "score": repo.overall_score,
            "review_id": review.review_id if review else None,
            "headline": f"{repo.repo_id}: {repo.grade} ({repo.overall_score})",
        },
    )
