"""GA-9 Recommendation Feedback — Gen2 recommendations remain immutable.
Feedback produces adjusted wrappers only.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformConfidence,
    PlatformProvenance, platform_version_for, generate_id,
)

FEEDBACK_VERSION: str = "feedback/1.0"


@dataclass(frozen=True)
class RecommendationFeedback(PlatformResult):
    """Feedback on a Gen2 recommendation. Gen2 object is NEVER modified."""
    recommendation_id: str = ""
    recommendation_title: str = ""
    feedback_type: str = "adopted"
    feedback_at: datetime | None = None
    evidence: str = ""
    provided_by: str = ""  # team/system that provided the feedback


@dataclass(frozen=True)
class ConfidenceEvolution(PlatformResult):
    """How the confidence of a rule evolves over time based on outcomes."""
    rule_id: str = ""
    base_confidence: float = 0.8
    adjusted_confidence: float = 0.8
    adopted_count: int = 0
    ignored_count: int = 0
    rejected_count: int = 0
    adjustment_history: tuple[str, ...] = ()

    @property
    def net_adjustment(self) -> float:
        return round(self.adjusted_confidence - self.base_confidence, 4)


@dataclass(frozen=True)
class AdjustedRecommendation(PlatformResult):
    """A wrapper around a Gen2 recommendation with learning-adjusted confidence.

    The original Gen2 recommendation is NEVER modified. This wrapper carries
    the adjusted confidence from feedback history.
    """
    recommendation_id: str = ""
    recommendation_title: str = ""
    original_confidence: float = 0.0
    adjusted_confidence: float = 0.0
    feedback_count: int = 0
    most_recent_outcome: str = ""

    @classmethod
    def build(
        cls,
        recommendation_id: str,
        recommendation_title: str,
        original_confidence: float,
        confidence_evolution: ConfidenceEvolution,
    ) -> "AdjustedRecommendation":
        vers = platform_version_for("learning", FEEDBACK_VERSION)
        return cls(
            identity=generate_id("adjrec", recommendation_id, scope=PlatformScope.ORGANIZATION),
            recommendation_id=recommendation_id,
            recommendation_title=recommendation_title,
            original_confidence=original_confidence,
            adjusted_confidence=confidence_evolution.adjusted_confidence,
            feedback_count=confidence_evolution.adopted_count + confidence_evolution.ignored_count + confidence_evolution.rejected_count,
            version=vers, provenance=PlatformProvenance(engine_name="feedback", engine_version=FEEDBACK_VERSION),
            confidence=PlatformConfidence(
                score=confidence_evolution.adjusted_confidence,
                source="feedback-engine",
                explanation=f"Adjusted from {original_confidence:.2f} based on {confidence_evolution.adopted_count} adoptions, {confidence_evolution.rejected_count} rejections",
            ),
        )


@dataclass(frozen=True)
class RecommendationStatistics(PlatformResult):
    """Statistics about feedback across all recommendations."""
    organization_id: str = ""
    total_recommendations: int = 0
    with_feedback: int = 0
    avg_adjusted_confidence: float = 0.0
    avg_net_adjustment: float = 0.0


class RecommendationFeedbackEngine:
    """Manages feedback on recommendations and computes confidence evolution.

    Gen2 recommendations are NEVER modified. This engine maintains
    feedback records separately and produces AdjustedRecommendation wrappers.
    """

    _ADOPTION_BOOST: float = 0.02
    _REJECTION_PENALTY: float = 0.05
    _CONFIDENCE_MIN: float = 0.30
    _CONFIDENCE_MAX: float = 0.95

    def __init__(self) -> None:
        self._feedback: dict[str, list[RecommendationFeedback]] = {}
        self._evolutions: dict[str, ConfidenceEvolution] = {}

    def record_feedback(
        self,
        recommendation_id: str,
        recommendation_title: str,
        feedback_type: str,
        evidence: str = "",
        provided_by: str = "",
    ) -> RecommendationFeedback:
        import datetime as dt
        vers = platform_version_for("learning", FEEDBACK_VERSION)
        fb = RecommendationFeedback(
            identity=generate_id("fb", recommendation_id, feedback_type, scope=PlatformScope.ORGANIZATION),
            recommendation_id=recommendation_id,
            recommendation_title=recommendation_title,
            feedback_type=feedback_type,
            feedback_at=dt.datetime.now(dt.UTC),
            evidence=evidence,
            provided_by=provided_by,
            version=vers, provenance=PlatformProvenance(engine_name="feedback", engine_version=FEEDBACK_VERSION),
        )
        self._feedback.setdefault(recommendation_id, []).append(fb)
        self._update_evolution(recommendation_id, feedback_type)
        return fb

    def _update_evolution(self, recommendation_id: str, feedback_type: str) -> None:
        current = self._evolutions.get(recommendation_id)
        if current is None:
            current = ConfidenceEvolution(
                identity=generate_id("cev", recommendation_id, scope=PlatformScope.ORGANIZATION),
                rule_id=recommendation_id, base_confidence=0.8, adjusted_confidence=0.8,
            )
        adopted = current.adopted_count + (1 if feedback_type == "adopted" else 0)
        ignored = current.ignored_count + (1 if feedback_type == "ignored" else 0)
        rejected = current.rejected_count + (1 if feedback_type == "rejected" else 0)
        adjusted = current.adjusted_confidence
        if feedback_type == "adopted":
            adjusted = min(self._CONFIDENCE_MAX, adjusted + self._ADOPTION_BOOST)
        elif feedback_type == "rejected":
            adjusted = max(self._CONFIDENCE_MIN, adjusted - self._REJECTION_PENALTY)
        import dataclasses
        self._evolutions[recommendation_id] = dataclasses.replace(
            current, adopted_count=adopted, ignored_count=ignored,
            rejected_count=rejected, adjusted_confidence=round(adjusted, 4),
        )

    def adjusted_recommendation(self, recommendation_id: str, recommendation_title: str, original_confidence: float = 0.8) -> AdjustedRecommendation:
        evo = self._evolutions.get(
            recommendation_id,
            ConfidenceEvolution(identity="", rule_id=recommendation_id, base_confidence=original_confidence, adjusted_confidence=original_confidence),
        )
        return AdjustedRecommendation.build(recommendation_id, recommendation_title, original_confidence, evo)

    def all_feedback(self, recommendation_id: str = "") -> tuple[RecommendationFeedback, ...]:
        if recommendation_id:
            return tuple(self._feedback.get(recommendation_id, []))
        return tuple(fb for fbs in self._feedback.values() for fb in fbs)

    def statistics(self, organization_id: str = "") -> RecommendationStatistics:
        total = len(self._evolutions)
        with_fb = sum(1 for fbs in self._feedback.values() if fbs)
        avg_conf = (sum(e.adjusted_confidence for e in self._evolutions.values()) / total) if total > 0 else 0.0
        avg_net = (sum(e.net_adjustment for e in self._evolutions.values()) / total) if total > 0 else 0.0
        vers = platform_version_for("learning", FEEDBACK_VERSION)
        return RecommendationStatistics(
            identity=generate_id("recstats", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id, total_recommendations=total,
            with_feedback=with_fb, avg_adjusted_confidence=round(avg_conf, 4),
            avg_net_adjustment=round(avg_net, 4),
            version=vers, provenance=PlatformProvenance(engine_name="feedback", engine_version=FEEDBACK_VERSION),
        )


# Part 8 additional types
@dataclass(frozen=True)
class RecommendationHistory(PlatformResult):
    """Full history of feedback for a recommendation."""
    recommendation_id: str = ""
    feedback_records: tuple[RecommendationFeedback, ...] = ()
    latest_outcome: str = ""

    @classmethod
    def build(cls, recommendation_id: str, feedback_records: tuple[RecommendationFeedback, ...]) -> "RecommendationHistory":
        latest = feedback_records[-1].feedback_type if feedback_records else ""
        vers = platform_version_for("learning", FEEDBACK_VERSION)
        return cls(
            identity=generate_id("rhist", recommendation_id, scope=PlatformScope.ORGANIZATION),
            recommendation_id=recommendation_id,
            feedback_records=feedback_records,
            latest_outcome=latest,
            version=vers, provenance=PlatformProvenance(engine_name="feedback", engine_version=FEEDBACK_VERSION),
        )


@dataclass(frozen=True)
class RecommendationLearning(PlatformResult):
    """What the platform has learned about a specific recommendation rule."""
    rule_id: str = ""
    total_generated: int = 0
    total_acted_upon: int = 0
    current_confidence: float = 0.8
    confidence_trend: str = "stable"

    @classmethod
    def build(cls, rule_id: str, confidence_evolution: ConfidenceEvolution) -> "RecommendationLearning":
        vers = platform_version_for("learning", FEEDBACK_VERSION)
        total = confidence_evolution.adopted_count + confidence_evolution.ignored_count + confidence_evolution.rejected_count
        net = confidence_evolution.net_adjustment
        trend = "improving" if net > 0 else "declining" if net < 0 else "stable"
        return cls(
            identity=generate_id("rlearn", rule_id, scope=PlatformScope.ORGANIZATION),
            rule_id=rule_id, total_generated=total,
            total_acted_upon=confidence_evolution.adopted_count,
            current_confidence=confidence_evolution.adjusted_confidence,
            confidence_trend=trend,
            version=vers, provenance=PlatformProvenance(engine_name="feedback", engine_version=FEEDBACK_VERSION),
        )