"""Execution Confidence Engine (E4) — policy-gated confidence scoring.

REUSES GA-7E ``ConfidenceAggregator`` (program section 8) and maps the
aggregate to Product Primitive ``ConfidenceScore`` with policy thresholds
from program section 7.9:

  >= 0.90  auto_apply
  0.60-0.89 human_review
  < 0.60   discard

Soft dep on Program 14 calibration: OLP can plug in via ``calibration_factor``
without changing this interface.
"""
from __future__ import annotations

from venruk.intelligence.explainability.confidence import ConfidenceAggregator
from venruk.product.execution.models import (
    ConfidenceScore,
    PatchCandidate,
    ValidationResult,
)

DEFAULT_AUTO_APPLY_THRESHOLD = 0.90
DEFAULT_REVIEW_THRESHOLD = 0.60

_COMPLEXITY_PENALTY = {"low": 0.0, "medium": 0.05, "high": 0.15}
_SECURITY_BONUS = {"positive": 0.05, "neutral": 0.0, "negative": -0.10}


class ExecutionConfidenceEngine:
    """Compose aggregator + validation + generation signals into ConfidenceScore."""

    def __init__(
        self,
        *,
        auto_apply_threshold: float = DEFAULT_AUTO_APPLY_THRESHOLD,
        review_threshold: float = DEFAULT_REVIEW_THRESHOLD,
        calibration_factor: float = 1.0,
    ) -> None:
        self._auto = auto_apply_threshold
        self._review = review_threshold
        self._calibration = max(0.0, min(1.0, calibration_factor))
        self._aggregator = ConfidenceAggregator()

    def score(
        self,
        candidate: PatchCandidate,
        validation: ValidationResult,
        *,
        root_cause_confidence: float = 0.0,
    ) -> ConfidenceScore:
        """Score one validated candidate and emit recommended_action."""
        validation_score = self._validation_dimension(validation)
        security_dim = 0.9 if validation.security else 0.3
        if candidate.security_impact == "positive":
            security_dim = min(1.0, security_dim + 0.1)

        breakdown = self._aggregator.aggregate(
            reasoning_confidence=root_cause_confidence,
            repository_evidence=candidate.generation_confidence,
            rule_confidence=validation_score,
            memory_confidence=0.0,
            pattern_confidence=0.0,
            correlation_confidence=0.0,
            dna_confidence=0.0,
            notes=f"patch={candidate.patch_id}",
        )

        overall = breakdown.final_confidence
        overall -= _COMPLEXITY_PENALTY.get(candidate.complexity, 0.1)
        overall += _SECURITY_BONUS.get(candidate.security_impact, 0.0)
        if not validation.architecture:
            overall -= 0.15
        if not validation.benchmarks:
            overall -= 0.05
        overall = round(max(0.0, min(1.0, overall * self._calibration)), 4)

        action = self._recommended_action(overall, validation.passed)
        regression_risk = 0.0 if validation.regression else 0.4

        return ConfidenceScore(
            patch_id=candidate.patch_id,
            historical_success=0.0,  # OLP calibration plugs in (Program 14)
            repository_similarity=candidate.generation_confidence,
            architecture=1.0 if validation.architecture else 0.0,
            regression_risk=regression_risk,
            validation=validation_score,
            security=security_dim,
            coverage=validation_score,
            overall=overall,
            recommended_action=action,
        )

    def _validation_dimension(self, validation: ValidationResult) -> float:
        checks = (
            validation.compile,
            validation.tests,
            validation.security,
            validation.architecture,
            validation.benchmarks,
            validation.regression,
        )
        return round(sum(1 for c in checks if c) / len(checks), 4)

    def _recommended_action(self, overall: float, passed: bool) -> str:
        if not passed:
            return "discard"
        if overall >= self._auto:
            return "auto_apply"
        if overall >= self._review:
            return "human_review"
        return "discard"
