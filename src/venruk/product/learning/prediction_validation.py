"""Prediction validation — ENG-0207 forecast backtesting loop (L3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.product.learning.models import OutcomeRecord, ValidationVerdict

_PREDICTION_CLASSES: tuple[str, ...] = (
    "ci_lint",
    "ci_test_regression",
    "ci_scanner_recall",
    "ci_dogfood_gate",
    "execution",
    "security",
    "tech_debt",
)


@dataclass(frozen=True)
class PredictionValidationResult:
    verdicts: tuple[ValidationVerdict, ...]
    accepted: int
    rejected: int
    regressions: int
    mean_accuracy: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "rejected": self.rejected,
            "regressions": self.regressions,
            "mean_accuracy": self.mean_accuracy,
            "count": len(self.verdicts),
        }


class PredictionValidator:
    """Backtest predicted confidence against realized outcomes (closes audit gap)."""

    ACCURACY_ACCEPT_THRESHOLD = 0.7

    def validate_batch(
        self,
        outcomes: list[OutcomeRecord],
        *,
        organization: str,
    ) -> PredictionValidationResult:
        verdicts: list[ValidationVerdict] = []
        accepted = rejected = regressions = 0
        accuracies: list[float] = []

        for outcome in outcomes:
            if outcome.organization != organization:
                continue
            predicted = outcome.confidence_predicted
            if predicted <= 0:
                continue

            actual = self._realized_confidence(outcome)
            accuracy = round(1.0 - abs(predicted - actual), 4)
            accuracies.append(accuracy)

            if outcome.final_outcome == "regression":
                verdict_label = "regression"
                regressions += 1
            elif accuracy >= self.ACCURACY_ACCEPT_THRESHOLD:
                verdict_label = "accepted"
                accepted += 1
            else:
                verdict_label = "rejected"
                rejected += 1

            prediction_class = self._prediction_class(outcome)
            target_ref = f"pred.{prediction_class}.{outcome.outcome_id}"

            verdicts.append(
                ValidationVerdict.build(
                    target_kind="prediction",
                    target_ref=target_ref,
                    verdict=verdict_label,
                    confidence_predicted=predicted,
                    confidence_actual=actual,
                    organization=organization,
                    regression=outcome.final_outcome == "regression",
                    outcome_id=outcome.outcome_id,
                )
            )

        mean_accuracy = round(sum(accuracies) / len(accuracies), 4) if accuracies else 0.0
        return PredictionValidationResult(
            verdicts=tuple(verdicts),
            accepted=accepted,
            rejected=rejected,
            regressions=regressions,
            mean_accuracy=mean_accuracy,
        )

    def _realized_confidence(self, outcome: OutcomeRecord) -> float:
        raw = outcome.validation_results.get("confidence_actual")
        if raw is not None:
            return float(raw)
        if outcome.final_outcome in ("merged", "improvement"):
            return 1.0
        if outcome.final_outcome in ("rejected", "rollback", "false_positive"):
            return 0.0
        if outcome.final_outcome == "regression":
            return 0.0
        return 0.5

    def _prediction_class(self, outcome: OutcomeRecord) -> str:
        issue = outcome.issue_type or "unknown"
        if issue in _PREDICTION_CLASSES:
            return issue
        if issue.startswith("ci_"):
            return issue
        return "execution"
