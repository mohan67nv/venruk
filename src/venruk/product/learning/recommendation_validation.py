"""Recommendation validation — outcome ↔ ENG-0209 feedback loop (L3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.learning.fabric import LearningFabric
from venruk.product.learning.models import OutcomeRecord, ValidationVerdict

_OUTCOME_TO_FEEDBACK: dict[str, str] = {
    "merged": "adopted",
    "improvement": "adopted",
    "rejected": "rejected",
    "regression": "rejected",
    "rollback": "rejected",
    "deferred": "ignored",
    "false_positive": "rejected",
}

_OUTCOME_TO_VERDICT: dict[str, str] = {
    "merged": "accepted",
    "improvement": "accepted",
    "rejected": "rejected",
    "regression": "regression",
    "rollback": "rejected",
    "deferred": "ignored",
    "false_positive": "rejected",
}


@dataclass(frozen=True)
class RecommendationValidationResult:
    verdicts: tuple[ValidationVerdict, ...]
    accepted: int
    rejected: int
    regressions: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "rejected": self.rejected,
            "regressions": self.regressions,
            "count": len(self.verdicts),
        }


class RecommendationValidator:
    """Match outcomes to recommendations and wire RecommendationFeedbackEngine."""

    def __init__(self, fabric: LearningFabric) -> None:
        self._fabric = fabric

    def validate_batch(
        self,
        outcomes: list[OutcomeRecord],
        *,
        organization: str,
    ) -> RecommendationValidationResult:
        verdicts: list[ValidationVerdict] = []
        accepted = rejected = regressions = 0

        for outcome in outcomes:
            if outcome.organization != organization:
                continue
            ref, title = self._recommendation_ref(outcome)
            if not ref:
                continue
            feedback_type = _OUTCOME_TO_FEEDBACK.get(outcome.final_outcome, "ignored")
            verdict_label = _OUTCOME_TO_VERDICT.get(outcome.final_outcome, "ignored")
            is_regression = verdict_label == "regression"

            self._fabric.feedback(
                ref,
                title,
                feedback_type,
                organization_id=organization,
            )

            actual = self._actual_confidence(outcome)
            predicted = outcome.confidence_predicted or 0.8
            verdict = ValidationVerdict.build(
                target_kind="recommendation",
                target_ref=ref,
                verdict=verdict_label,
                confidence_predicted=predicted,
                confidence_actual=actual,
                organization=organization,
                regression=is_regression,
                outcome_id=outcome.outcome_id,
            )
            verdicts.append(verdict)

            if verdict_label == "accepted":
                accepted += 1
            elif verdict_label == "rejected":
                rejected += 1
            if is_regression:
                regressions += 1

        return RecommendationValidationResult(
            verdicts=tuple(verdicts),
            accepted=accepted,
            rejected=rejected,
            regressions=regressions,
        )

    def _recommendation_ref(self, outcome: OutcomeRecord) -> tuple[str, str]:
        meta = outcome.learning_metadata
        ref = str(
            meta.get("recommendation_ref")
            or meta.get("recommendation_id")
            or outcome.execution_ref
            or ""
        ).strip()
        title = str(
            meta.get("recommendation_title")
            or outcome.fix_strategy
            or outcome.issue_type
            or ref
        ).strip()
        return ref, title

    def _actual_confidence(self, outcome: OutcomeRecord) -> float:
        raw = outcome.validation_results.get("confidence_actual")
        if raw is not None:
            return float(raw)
        if outcome.final_outcome in ("merged", "improvement"):
            return 1.0
        if outcome.final_outcome in ("rejected", "rollback", "false_positive"):
            return 0.0
        if outcome.final_outcome == "regression":
            return 0.2
        return 0.5
