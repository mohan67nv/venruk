"""Decision candidates — pre-Phase 6 records, not Decision Records (Wave D)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.platform import generate_id
from venruk.workflow.models import Review


@dataclass(frozen=True)
class DecisionCandidate:
    candidate_id: str
    review_id: str
    recommendation_id: str
    title: str
    status: str
    recorded_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "review_id": self.review_id,
            "recommendation_id": self.recommendation_id,
            "title": self.title,
            "status": self.status,
            "recorded_at": self.recorded_at.isoformat(),
            "phase": "candidate",
        }


class DecisionCandidateRegistry:
    """Record recommendation → candidate decisions for Phase 6 promotion."""

    def __init__(self) -> None:
        self._candidates: list[DecisionCandidate] = []

    def record_from_review(self, review: Review) -> list[DecisionCandidate]:
        created: list[DecisionCandidate] = []
        for rec in review.recommendations:
            rd = rec.to_dict() if hasattr(rec, "to_dict") else {"title": str(rec)}
            rec_id = str(rd.get("recommendation_id") or rd.get("id") or "")
            title = str(rd.get("title") or rec_id)
            candidate = DecisionCandidate(
                candidate_id=generate_id("decision-candidate", review.review_id, rec_id),
                review_id=review.review_id,
                recommendation_id=rec_id,
                title=title,
                status=str(rd.get("status", "proposed")),
            )
            self._candidates.append(candidate)
            created.append(candidate)
        return created

    def list_candidates(self) -> list[DecisionCandidate]:
        return list(self._candidates)

    def export(self) -> dict[str, Any]:
        return {
            "schema": "decision-candidate/1.0",
            "count": len(self._candidates),
            "candidates": [c.to_dict() for c in self._candidates],
        }
