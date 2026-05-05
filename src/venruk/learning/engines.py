"""GA-9B/9C Learning Engines — Pattern, Trend, Evolution, Outcome, Historical Search.

All deterministic. No AI. No ML.
Input: sequences of immutable snapshots.
Output: patterns, trends, outcomes, evolution summaries.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, UTC
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformConfidence,
    PlatformProvenance, platform_version_for, generate_id,
)
from venruk.learning.snapshot import SNAPSHOT_VERSION, BaseSnapshot

LEARNING_VERSION: str = "learning/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# Trend Engine
# ══════════════════════════════════════════════════════════════════════════════

class TrendDirection(str, Enum):
    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"
    VOLATILE = "volatile"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True)
class Trend(PlatformResult):
    """A detected metric trend over a sequence of snapshots."""
    subject_id: str = ""
    metric: str = ""
    direction: str = TrendDirection.INSUFFICIENT_DATA.value
    current_value: float = 0.0
    previous_value: float = 0.0
    change_pct: float = 0.0
    snapshot_count: int = 0
    window: int = 5

    @classmethod
    def build(
        cls,
        subject_id: str,
        metric: str,
        values: list[float],
        window: int = 5,
    ) -> "Trend":
        n = len(values)
        if n < 2:
            direction = TrendDirection.INSUFFICIENT_DATA
            conf, cur, prev, chg = 0.1, values[-1] if values else 0.0, 0.0, 0.0
        else:
            cur = sum(values[-min(window, n):]) / min(window, n)
            prev = sum(values[:min(window, n)]) / min(window, n)
            chg = ((cur - prev) / prev * 100) if prev > 0 else 0.0
            if abs(chg) < 5:  direction = TrendDirection.STABLE
            elif chg > 5:     direction = TrendDirection.IMPROVING
            elif chg < -5:    direction = TrendDirection.DEGRADING
            else:              direction = TrendDirection.VOLATILE
            conf = min(0.95, n / (window * 2))

        tid = generate_id("trend", subject_id, metric, direction.value, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", LEARNING_VERSION)
        return cls(
            identity=tid, subject_id=subject_id, metric=metric,
            direction=direction.value, current_value=round(cur, 4),
            previous_value=round(prev, 4), change_pct=round(chg, 2),
            snapshot_count=n, window=window,
            version=vers, provenance=PlatformProvenance(engine_name="trend", engine_version=LEARNING_VERSION),
            confidence=PlatformConfidence(score=round(min(0.95, n/(window*2+1)), 4), source="trend-engine"),
        )

    @property
    def is_improving(self) -> bool:
        return self.direction == TrendDirection.IMPROVING.value

    @property
    def is_degrading(self) -> bool:
        return self.direction == TrendDirection.DEGRADING.value


class TrendEngine:
    """Compute trends from snapshot sequences."""

    def compute_trend(self, snapshots: list[BaseSnapshot], metric: str) -> Trend | None:
        values = [getattr(s, metric, None) for s in snapshots]
        values = [v for v in values if isinstance(v, (int, float))]
        if not values:
            return None
        subject_id = snapshots[0].subject_id if snapshots else ""
        return Trend.build(subject_id, metric, values)

    def compute_trends(
        self, snapshots: list[BaseSnapshot], metrics: list[str] | None = None
    ) -> tuple[Trend, ...]:
        if not snapshots:
            return ()
        default_metrics = ["health_score", "total_entities", "shared_entities",
                           "total_decisions", "total_risks", "overall_score"]
        target_metrics = metrics or default_metrics
        trends = []
        for metric in target_metrics:
            t = self.compute_trend(snapshots, metric)
            if t is not None:
                trends.append(t)
        return tuple(trends)


# ══════════════════════════════════════════════════════════════════════════════
# Pattern Engine
# ══════════════════════════════════════════════════════════════════════════════

class PatternType(str, Enum):
    RECURRING_DECISION = "recurring_decision"
    RECURRING_HEALTH_DECLINE = "recurring_health_decline"
    KNOWLEDGE_GROWTH = "knowledge_growth"
    STANDARD_ADOPTION = "standard_adoption"
    CAPABILITY_DUPLICATION = "capability_duplication"
    OWNERSHIP_GAP_RECURRENCE = "ownership_gap_recurrence"


@dataclass(frozen=True)
class Pattern(PlatformResult):
    """A recurring pattern detected across multiple snapshots."""
    subject_id: str = ""
    pattern_type: str = ""
    occurrences: int = 0
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    description: str = ""
    supporting_snapshot_ids: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        subject_id: str,
        pattern_type: PatternType,
        occurrences: int,
        description: str,
        supporting_snapshot_ids: tuple[str, ...] = (),
        first_seen: datetime | None = None,
        last_seen: datetime | None = None,
    ) -> "Pattern":
        pid = generate_id("pat", subject_id, pattern_type.value, str(occurrences), scope=PlatformScope.ORGANIZATION)
        conf = min(0.95, occurrences / 10.0)
        vers = platform_version_for("learning", LEARNING_VERSION)
        return cls(
            identity=pid, subject_id=subject_id,
            pattern_type=pattern_type.value, occurrences=occurrences,
            description=description, supporting_snapshot_ids=supporting_snapshot_ids,
            first_seen=first_seen, last_seen=last_seen,
            version=vers, provenance=PlatformProvenance(engine_name="pattern", engine_version=LEARNING_VERSION),
            confidence=PlatformConfidence(score=round(conf, 4), source="pattern-engine"),
        )


class PatternEngine:
    """Detect recurring patterns from snapshot sequences. Minimum 3 occurrences."""

    MIN_OCCURRENCES: int = 3

    def detect_patterns(self, snapshots: list[BaseSnapshot]) -> tuple[Pattern, ...]:
        if len(snapshots) < self.MIN_OCCURRENCES:
            return ()
        subject_id = snapshots[0].subject_id
        patterns: list[Pattern] = []

        # Pattern 1: recurring high-priority decisions
        high_pri_counts = [
            getattr(s, "high_priority_decisions", 0) for s in snapshots
        ]
        consistently_high = sum(1 for v in high_pri_counts if v > 0)
        if consistently_high >= self.MIN_OCCURRENCES:
            patterns.append(Pattern.build(
                subject_id, PatternType.RECURRING_DECISION, consistently_high,
                f"High-priority decisions appeared in {consistently_high}/{len(snapshots)} snapshots",
                supporting_snapshot_ids=tuple(s.snapshot_id for s in snapshots),
                first_seen=snapshots[0].produced_at, last_seen=snapshots[-1].produced_at,
            ))

        # Pattern 2: knowledge growth
        entity_counts = [getattr(s, "total_entities", 0) for s in snapshots]
        if len(entity_counts) >= 2 and entity_counts[-1] > entity_counts[0]:
            growth_snapshots = sum(1 for i in range(1, len(entity_counts)) if entity_counts[i] >= entity_counts[i-1])
            if growth_snapshots >= self.MIN_OCCURRENCES:
                patterns.append(Pattern.build(
                    subject_id, PatternType.KNOWLEDGE_GROWTH, growth_snapshots,
                    f"Organization knowledge grew consistently in {growth_snapshots}/{len(snapshots)-1} periods",
                    supporting_snapshot_ids=tuple(s.snapshot_id for s in snapshots),
                    first_seen=snapshots[0].produced_at, last_seen=snapshots[-1].produced_at,
                ))

        # Pattern 3: recurring high risks
        risk_counts = [getattr(s, "total_risks", 0) for s in snapshots]
        high_risk = sum(1 for v in risk_counts if v > 2)
        if high_risk >= self.MIN_OCCURRENCES:
            patterns.append(Pattern.build(
                subject_id, PatternType.CAPABILITY_DUPLICATION, high_risk,
                f"High risk count (>2) persisted in {high_risk}/{len(snapshots)} snapshots",
                supporting_snapshot_ids=tuple(s.snapshot_id for s in snapshots),
                first_seen=snapshots[0].produced_at, last_seen=snapshots[-1].produced_at,
            ))

        return tuple(patterns)


# ══════════════════════════════════════════════════════════════════════════════
# Evolution Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class EvolutionSummary(PlatformResult):
    """Summary of how a subject has evolved over time."""
    subject_id: str = ""
    snapshot_count: int = 0
    start_value: float = 0.0
    end_value: float = 0.0
    improvement: float = 0.0
    direction: str = TrendDirection.INSUFFICIENT_DATA.value
    metric: str = ""
    periods_improving: int = 0
    periods_degrading: int = 0

    @classmethod
    def build(cls, subject_id: str, metric: str, snapshots: list[BaseSnapshot]) -> "EvolutionSummary":
        values = [v for s in snapshots if isinstance(v := getattr(s, metric, None), (int, float))]
        n = len(values)
        if n < 2:
            return cls(identity=generate_id("evo", subject_id, metric, scope=PlatformScope.ORGANIZATION),
                       subject_id=subject_id, metric=metric, snapshot_count=n,
                       version=platform_version_for("learning", LEARNING_VERSION),
                       provenance=PlatformProvenance(engine_name="evolution", engine_version=LEARNING_VERSION))
        improving = sum(1 for i in range(1, n) if values[i] > values[i-1])
        degrading = sum(1 for i in range(1, n) if values[i] < values[i-1])
        improvement = values[-1] - values[0]
        direction = (TrendDirection.IMPROVING.value if improvement > 0
                     else TrendDirection.DEGRADING.value if improvement < 0
                     else TrendDirection.STABLE.value)
        return cls(
            identity=generate_id("evo", subject_id, metric, str(n), scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, metric=metric, snapshot_count=n,
            start_value=values[0], end_value=values[-1],
            improvement=round(improvement, 4), direction=direction,
            periods_improving=improving, periods_degrading=degrading,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="evolution", engine_version=LEARNING_VERSION),
            confidence=PlatformConfidence(score=min(0.95, n / 10.0), source="evolution-engine"),
        )


class EvolutionEngine:
    """Track how subjects evolve across snapshot sequences."""

    def evolution(
        self, subject_id: str, snapshots: list[BaseSnapshot], metrics: list[str] | None = None
    ) -> tuple[EvolutionSummary, ...]:
        default_metrics = ["overall_score", "health_score", "total_entities", "shared_entities", "total_risks"]
        target = metrics or default_metrics
        return tuple(EvolutionSummary.build(subject_id, m, snapshots) for m in target)


# ══════════════════════════════════════════════════════════════════════════════
# Outcome Engine — Recommendation Feedback
# ══════════════════════════════════════════════════════════════════════════════

class OutcomeType(str, Enum):
    ADOPTED = "adopted"
    IGNORED = "ignored"
    REJECTED = "rejected"
    PARTIAL = "partial"
    OUTDATED = "outdated"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RecommendationOutcome(PlatformResult):
    """The observed outcome of an organization recommendation."""
    recommendation_id: str = ""
    recommendation_title: str = ""
    outcome_type: str = OutcomeType.UNKNOWN.value
    recorded_at: datetime | None = None
    evidence: str = ""
    before_snapshot_id: str = ""
    after_snapshot_id: str = ""

    @classmethod
    def build(
        cls,
        recommendation_id: str,
        recommendation_title: str,
        outcome_type: OutcomeType,
        evidence: str = "",
        before_snapshot_id: str = "",
        after_snapshot_id: str = "",
    ) -> "RecommendationOutcome":
        import datetime as dt
        now = dt.datetime.now(dt.UTC)
        oid = generate_id("outcome", recommendation_id, outcome_type.value, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", LEARNING_VERSION)
        return cls(
            identity=oid, recommendation_id=recommendation_id,
            recommendation_title=recommendation_title, outcome_type=outcome_type.value,
            recorded_at=now, evidence=evidence,
            before_snapshot_id=before_snapshot_id, after_snapshot_id=after_snapshot_id,
            version=vers, provenance=PlatformProvenance(engine_name="outcome", engine_version=LEARNING_VERSION),
            confidence=PlatformConfidence(
                score=0.9 if outcome_type in (OutcomeType.ADOPTED, OutcomeType.REJECTED) else 0.5,
                source="outcome-engine",
            ),
        )

    @property
    def was_adopted(self) -> bool:
        return self.outcome_type == OutcomeType.ADOPTED.value


@dataclass(frozen=True)
class OutcomeSummary(PlatformResult):
    """Aggregated summary of all recommendation outcomes."""
    organization_id: str = ""
    total: int = 0
    adopted: int = 0
    ignored: int = 0
    rejected: int = 0
    unknown: int = 0
    adoption_rate: float = 0.0
    outcomes: tuple[RecommendationOutcome, ...] = ()

    @classmethod
    def build(cls, organization_id: str, outcomes: tuple[RecommendationOutcome, ...]) -> "OutcomeSummary":
        total = len(outcomes)
        adopted = sum(1 for o in outcomes if o.outcome_type == OutcomeType.ADOPTED.value)
        ignored = sum(1 for o in outcomes if o.outcome_type == OutcomeType.IGNORED.value)
        rejected = sum(1 for o in outcomes if o.outcome_type == OutcomeType.REJECTED.value)
        unknown = total - adopted - ignored - rejected
        rate = adopted / total if total > 0 else 0.0
        vers = platform_version_for("learning", LEARNING_VERSION)
        return cls(
            identity=generate_id("outcome-summary", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id, total=total, adopted=adopted,
            ignored=ignored, rejected=rejected, unknown=unknown,
            adoption_rate=round(rate, 4), outcomes=outcomes,
            version=vers, provenance=PlatformProvenance(engine_name="outcome", engine_version=LEARNING_VERSION),
        )


class OutcomeEngine:
    """Track and analyze recommendation outcomes."""

    def __init__(self) -> None:
        self._outcomes: dict[str, list[RecommendationOutcome]] = {}

    def record_outcome(
        self,
        organization_id: str,
        recommendation_id: str,
        recommendation_title: str,
        outcome_type: OutcomeType,
        evidence: str = "",
        before_snapshot_id: str = "",
        after_snapshot_id: str = "",
    ) -> RecommendationOutcome:
        outcome = RecommendationOutcome.build(
            recommendation_id, recommendation_title, outcome_type,
            evidence, before_snapshot_id, after_snapshot_id,
        )
        self._outcomes.setdefault(organization_id, []).append(outcome)
        return outcome

    def outcomes(self, organization_id: str = "") -> tuple[RecommendationOutcome, ...]:
        if organization_id:
            return tuple(self._outcomes.get(organization_id, []))
        return tuple(o for outs in self._outcomes.values() for o in outs)

    def summary(self, organization_id: str) -> OutcomeSummary:
        return OutcomeSummary.build(organization_id, self.outcomes(organization_id))

    def detect_outcome(
        self,
        recommendation_id: str,
        recommendation_title: str,
        snapshots_before: list[BaseSnapshot],
        snapshots_after: list[BaseSnapshot],
    ) -> OutcomeType:
        """Deterministically classify outcome from snapshot comparison."""
        if not snapshots_after:
            return OutcomeType.UNKNOWN
        after_decisions = [getattr(s, "total_decisions", -1) for s in snapshots_after]
        before_decisions = [getattr(s, "total_decisions", -1) for s in snapshots_before]
        if (all(d > 0 for d in before_decisions) and
                all(d < (sum(before_decisions)/len(before_decisions)) for d in after_decisions)):
            return OutcomeType.ADOPTED
        return OutcomeType.UNKNOWN


# ══════════════════════════════════════════════════════════════════════════════
# Historical Search Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class HistoricalDelta(PlatformResult):
    """Delta between two snapshots."""
    subject_id: str = ""
    from_snapshot_id: str = ""
    to_snapshot_id: str = ""
    metric: str = ""
    from_value: float = 0.0
    to_value: float = 0.0
    delta: float = 0.0
    direction: str = ""
    description: str = ""

    @classmethod
    def build(
        cls, subject_id: str, metric: str,
        from_snap: BaseSnapshot, to_snap: BaseSnapshot,
    ) -> "HistoricalDelta":
        from_val = float(getattr(from_snap, metric, 0) or 0)
        to_val = float(getattr(to_snap, metric, 0) or 0)
        delta = to_val - from_val
        direction = "improved" if delta > 0 else "declined" if delta < 0 else "unchanged"
        return cls(
            identity=generate_id("hdelta", subject_id, metric, from_snap.snapshot_id, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, from_snapshot_id=from_snap.snapshot_id,
            to_snapshot_id=to_snap.snapshot_id, metric=metric,
            from_value=round(from_val, 4), to_value=round(to_val, 4),
            delta=round(delta, 4), direction=direction,
            description=f"'{metric}' {direction} by {abs(delta):.2f} ({from_val:.2f} → {to_val:.2f})",
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="historical-search", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class HistoricalSearchResult(PlatformResult):
    """Result of a historical search query."""
    query: str = ""
    subject_id: str = ""
    snapshots_searched: int = 0
    deltas: tuple[HistoricalDelta, ...] = ()
    summary: str = ""

    @property
    def is_empty(self) -> bool:
        return len(self.deltas) == 0


class HistoricalSearchEngine:
    """Answer questions about what changed over time."""

    def compare(
        self,
        subject_id: str,
        from_snapshot: BaseSnapshot,
        to_snapshot: BaseSnapshot,
        metrics: list[str] | None = None,
    ) -> HistoricalSearchResult:
        default_metrics = ["overall_score", "health_score", "total_entities",
                           "shared_entities", "total_decisions", "total_risks"]
        target = metrics or default_metrics
        deltas = tuple(
            HistoricalDelta.build(subject_id, m, from_snapshot, to_snapshot)
            for m in target
            if hasattr(from_snapshot, m) or hasattr(to_snapshot, m)
        )
        meaningful = tuple(d for d in deltas if d.delta != 0)
        summary = (
            f"{len(meaningful)} metric(s) changed between snapshots"
            if meaningful else "No significant changes detected"
        )
        return HistoricalSearchResult(
            identity=generate_id("hsearch", subject_id, from_snapshot.snapshot_id, scope=PlatformScope.ORGANIZATION),
            query=f"compare {from_snapshot.snapshot_id} → {to_snapshot.snapshot_id}",
            subject_id=subject_id,
            snapshots_searched=2,
            deltas=deltas,
            summary=summary,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="historical-search", engine_version=LEARNING_VERSION),
        )

    def what_changed(
        self, subject_id: str, snapshots: list[BaseSnapshot], metric: str
    ) -> tuple[HistoricalDelta, ...]:
        if len(snapshots) < 2:
            return ()
        return tuple(
            HistoricalDelta.build(subject_id, metric, snapshots[i-1], snapshots[i])
            for i in range(1, len(snapshots))
            if HistoricalDelta.build(subject_id, metric, snapshots[i-1], snapshots[i]).delta != 0
        )


# ══════════════════════════════════════════════════════════════════════════════
# Missing summary/statistics types — added for GA-9 completeness
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PatternAccumulator(PlatformResult):
    """Incremental pattern accumulator for O(1) live updates."""
    subject_id: str = ""
    patterns: tuple[Pattern, ...] = ()
    snapshot_count: int = 0

    def with_new_snapshot(self, new_patterns: tuple[Pattern, ...]) -> "PatternAccumulator":
        """Return new accumulator with additional patterns (immutable update)."""
        existing = {p.pattern_type: p for p in self.patterns}
        for np in new_patterns:
            existing[np.pattern_type] = np
        return PatternAccumulator(
            identity=self.identity, subject_id=self.subject_id,
            patterns=tuple(existing.values()), snapshot_count=self.snapshot_count + 1,
        )

    @classmethod
    def empty(cls, subject_id: str) -> "PatternAccumulator":
        from venruk.platform import generate_id, PlatformScope
        return cls(
            identity=generate_id("pacc", subject_id, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, patterns=(), snapshot_count=0,
        )


@dataclass(frozen=True)
class PatternSummary(PlatformResult):
    """Summary statistics for patterns detected in a subject."""
    subject_id: str = ""
    total_patterns: int = 0
    by_type: dict[str, int] = field(default_factory=dict)
    most_frequent_type: str = ""
    most_frequent_occurrences: int = 0

    @classmethod
    def build(cls, subject_id: str, patterns: tuple[Pattern, ...]) -> "PatternSummary":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        by_type: dict[str, int] = {}
        for p in patterns:
            by_type[p.pattern_type] = by_type.get(p.pattern_type, 0) + 1
        most_freq = max(by_type.items(), key=lambda x: x[1], default=("", 0))
        return cls(
            identity=generate_id("psum", subject_id, str(len(patterns)), scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, total_patterns=len(patterns),
            by_type=by_type, most_frequent_type=most_freq[0], most_frequent_occurrences=most_freq[1],
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="pattern", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class TrendSummary(PlatformResult):
    """Summary of all trends for a subject."""
    subject_id: str = ""
    total_trends: int = 0
    improving: int = 0
    degrading: int = 0
    stable: int = 0
    insufficient_data: int = 0
    overall_direction: str = ""

    @classmethod
    def build(cls, subject_id: str, trends: tuple[Trend, ...]) -> "TrendSummary":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        improving = sum(1 for t in trends if t.direction == TrendDirection.IMPROVING.value)
        degrading = sum(1 for t in trends if t.direction == TrendDirection.DEGRADING.value)
        stable = sum(1 for t in trends if t.direction == TrendDirection.STABLE.value)
        insuf = sum(1 for t in trends if t.direction == TrendDirection.INSUFFICIENT_DATA.value)
        overall = "improving" if improving > degrading else "degrading" if degrading > improving else "mixed"
        return cls(
            identity=generate_id("tsum", subject_id, str(len(trends)), scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, total_trends=len(trends),
            improving=improving, degrading=degrading, stable=stable, insufficient_data=insuf,
            overall_direction=overall,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="trend", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class TrendEvidence(PlatformResult):
    """Evidence supporting a specific trend conclusion."""
    trend_id: str = ""
    supporting_snapshot_ids: tuple[str, ...] = ()
    metric_values: tuple[float, ...] = ()
    explanation: str = ""


@dataclass(frozen=True)
class EvolutionTimeline(PlatformResult):
    """Timeline of evolution events for a subject."""
    subject_id: str = ""
    snapshots_analyzed: int = 0
    evolution_summaries: tuple[EvolutionSummary, ...] = ()
    start_at: Any = None
    end_at: Any = None


@dataclass(frozen=True)
class OutcomeStatistics(PlatformResult):
    """Detailed statistics about recommendation outcomes."""
    organization_id: str = ""
    total: int = 0
    adopted: int = 0
    ignored: int = 0
    rejected: int = 0
    partial: int = 0
    outdated: int = 0
    unknown: int = 0
    adoption_rate: float = 0.0
    success_rate: float = 0.0

    @classmethod
    def build(cls, organization_id: str, outcomes: tuple[RecommendationOutcome, ...]) -> "OutcomeStatistics":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        total = len(outcomes)
        adopted = sum(1 for o in outcomes if o.outcome_type == OutcomeType.ADOPTED.value)
        ignored = sum(1 for o in outcomes if o.outcome_type == OutcomeType.IGNORED.value)
        rejected = sum(1 for o in outcomes if o.outcome_type == OutcomeType.REJECTED.value)
        partial = sum(1 for o in outcomes if o.outcome_type == OutcomeType.PARTIAL.value)
        outdated = sum(1 for o in outcomes if o.outcome_type == OutcomeType.OUTDATED.value)
        unknown = total - adopted - ignored - rejected - partial - outdated
        adoption_rate = adopted / total if total > 0 else 0.0
        success_rate = (adopted + partial) / total if total > 0 else 0.0
        return cls(
            identity=generate_id("ostats", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id, total=total, adopted=adopted, ignored=ignored,
            rejected=rejected, partial=partial, outdated=outdated, unknown=unknown,
            adoption_rate=round(adoption_rate, 4), success_rate=round(success_rate, 4),
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="outcome", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class HistoricalQuery(PlatformResult):
    """Specification for a historical search query."""
    subject_id: str = ""
    metric: str = ""
    from_ts: Any = None
    to_ts: Any = None
    query_type: str = "compare"  # compare | what_changed | trend_history


@dataclass(frozen=True)
class HistoricalSummary(PlatformResult):
    """Aggregate summary of historical changes for a subject."""
    subject_id: str = ""
    metrics_analyzed: int = 0
    metrics_changed: int = 0
    improving_metrics: int = 0
    degrading_metrics: int = 0
    unchanged_metrics: int = 0
    snapshot_span_days: float = 0.0


# ══════════════════════════════════════════════════════════════════════════════
# Part 4: PatternGroup, PatternStatistics
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PatternGroup(PlatformResult):
    """A group of related patterns by type/subject."""
    group_id: str = ""
    pattern_type: str = ""
    subject_id: str = ""
    patterns: tuple[Pattern, ...] = ()
    total_occurrences: int = 0

    @classmethod
    def build(cls, pattern_type: str, subject_id: str, patterns: tuple[Pattern, ...]) -> "PatternGroup":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        return cls(
            identity=generate_id("pgroup", subject_id, pattern_type, scope=PlatformScope.ORGANIZATION),
            group_id=generate_id("pgroup", subject_id, pattern_type, scope=PlatformScope.ORGANIZATION),
            pattern_type=pattern_type, subject_id=subject_id, patterns=patterns,
            total_occurrences=sum(p.occurrences for p in patterns),
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="pattern", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class PatternStatistics(PlatformResult):
    """Statistical summary of all patterns for a subject."""
    subject_id: str = ""
    total_patterns: int = 0
    total_occurrences: int = 0
    avg_occurrences: float = 0.0
    max_occurrences: int = 0
    most_common_type: str = ""

    @classmethod
    def build(cls, subject_id: str, patterns: tuple[Pattern, ...]) -> "PatternStatistics":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        total = len(patterns)
        total_occ = sum(p.occurrences for p in patterns)
        avg = total_occ / total if total > 0 else 0.0
        max_occ = max((p.occurrences for p in patterns), default=0)
        by_type: dict[str, int] = {}
        for p in patterns:
            by_type[p.pattern_type] = by_type.get(p.pattern_type, 0) + p.occurrences
        most_common = max(by_type.items(), key=lambda x: x[1], default=("", 0))[0]
        return cls(
            identity=generate_id("pstats", subject_id, str(total), scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, total_patterns=total, total_occurrences=total_occ,
            avg_occurrences=round(avg, 2), max_occurrences=max_occ, most_common_type=most_common,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="pattern", engine_version=LEARNING_VERSION),
        )


# ══════════════════════════════════════════════════════════════════════════════
# Part 5: TrendStatistics, TrendCategory
# ══════════════════════════════════════════════════════════════════════════════

class TrendCategory(str, Enum):
    """Category of trend being tracked."""
    HEALTH = "health"
    KNOWLEDGE = "knowledge"
    RISK = "risk"
    CAPABILITY = "capability"
    OWNERSHIP = "ownership"
    TECHNOLOGY = "technology"
    ARCHITECTURE = "architecture"
    PERFORMANCE = "performance"


@dataclass(frozen=True)
class TrendStatistics(PlatformResult):
    """Statistical summary of all trends for a subject."""
    subject_id: str = ""
    total_trends: int = 0
    improving: int = 0
    degrading: int = 0
    stable: int = 0
    volatile: int = 0
    insufficient_data: int = 0
    avg_change_pct: float = 0.0
    most_improved_metric: str = ""
    most_declined_metric: str = ""

    @classmethod
    def build(cls, subject_id: str, trends: tuple[Trend, ...]) -> "TrendStatistics":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        improving = sum(1 for t in trends if t.direction == TrendDirection.IMPROVING.value)
        degrading = sum(1 for t in trends if t.direction == TrendDirection.DEGRADING.value)
        stable = sum(1 for t in trends if t.direction == TrendDirection.STABLE.value)
        volatile = sum(1 for t in trends if t.direction == TrendDirection.VOLATILE.value)
        insuf = sum(1 for t in trends if t.direction == TrendDirection.INSUFFICIENT_DATA.value)
        avg_chg = sum(t.change_pct for t in trends) / len(trends) if trends else 0.0
        best = max((t for t in trends), key=lambda t: t.change_pct, default=None)
        worst = min((t for t in trends), key=lambda t: t.change_pct, default=None)
        return cls(
            identity=generate_id("tstats", subject_id, str(len(trends)), scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, total_trends=len(trends),
            improving=improving, degrading=degrading, stable=stable, volatile=volatile, insufficient_data=insuf,
            avg_change_pct=round(avg_chg, 2),
            most_improved_metric=best.metric if best else "",
            most_declined_metric=worst.metric if worst else "",
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="trend", engine_version=LEARNING_VERSION),
        )


# ══════════════════════════════════════════════════════════════════════════════
# Part 7: OutcomeCategory, OutcomeConfidence
# ══════════════════════════════════════════════════════════════════════════════

class OutcomeCategory(str, Enum):
    """Category of recommendation outcome."""
    SUCCESSFUL = "successful"    # adopted and proved effective
    UNSUCCESSFUL = "unsuccessful" # adopted but no visible improvement
    PENDING = "pending"          # recently adopted, outcome unclear
    DECLINED = "declined"        # explicitly rejected
    EXPIRED = "expired"          # became outdated without action


@dataclass(frozen=True)
class OutcomeConfidence(PlatformResult):
    """Confidence in an outcome classification."""
    outcome_id: str = ""
    confidence_score: float = 0.0
    basis: str = ""  # "snapshot_comparison" | "explicit_feedback" | "inference"
    evidence_count: int = 0

    @classmethod
    def build(cls, outcome_id: str, score: float, basis: str, evidence_count: int = 0) -> "OutcomeConfidence":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance, PlatformConfidence
        return cls(
            identity=generate_id("oconf", outcome_id, scope=PlatformScope.ORGANIZATION),
            outcome_id=outcome_id, confidence_score=round(score, 4),
            basis=basis, evidence_count=evidence_count,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="outcome", engine_version=LEARNING_VERSION),
            confidence=PlatformConfidence(score=round(score, 4), source="outcome-confidence"),
        )


# ══════════════════════════════════════════════════════════════════════════════
# Final GA-9 missing items — Part 5, 6, 7, 9
# ══════════════════════════════════════════════════════════════════════════════

# Part 5: TrendHistory
@dataclass(frozen=True)
class TrendHistory(PlatformResult):
    """Historical record of how a trend has evolved over time."""
    subject_id: str = ""
    metric: str = ""
    trend_snapshots: tuple[Trend, ...] = ()

    @property
    def improved_over_time(self) -> bool:
        if len(self.trend_snapshots) < 2:
            return False
        return (self.trend_snapshots[-1].current_value > self.trend_snapshots[0].current_value)


# Part 6: Typed evolution models
@dataclass(frozen=True)
class RepositoryEvolution(EvolutionSummary):
    """Evolution summary for a single repository."""
    repo_id: str = ""


@dataclass(frozen=True)
class OrganizationEvolution(EvolutionSummary):
    """Evolution summary for an entire organization."""
    organization_id: str = ""
    repos_tracked: int = 0


@dataclass(frozen=True)
class CapabilityEvolution(EvolutionSummary):
    """Evolution summary for a capability across repositories."""
    capability_name: str = ""
    repo_count: int = 0


@dataclass(frozen=True)
class KnowledgeEvolution(EvolutionSummary):
    """Evolution of organization knowledge (entities, shared capabilities)."""
    entities_start: int = 0
    entities_end: int = 0


@dataclass(frozen=True)
class TechnologyEvolution(EvolutionSummary):
    """Evolution of technology adoption across repositories."""
    languages_added: tuple[str, ...] = ()
    frameworks_added: tuple[str, ...] = ()


@dataclass(frozen=True)
class ArchitectureEvolution(EvolutionSummary):
    """Evolution of architecture patterns across the organization."""
    patterns_emerged: int = 0
    patterns_retired: int = 0


@dataclass(frozen=True)
class OwnershipEvolution(EvolutionSummary):
    """Evolution of team ownership across the repository fleet."""
    ownership_gaps_resolved: int = 0
    ownership_gaps_opened: int = 0


@dataclass(frozen=True)
class EngineeringEvolution(PlatformResult):
    """Comprehensive engineering evolution across all dimensions."""
    organization_id: str = ""
    repository_evolution: tuple[RepositoryEvolution, ...] = ()
    knowledge_evolution: KnowledgeEvolution | None = None
    technology_evolution: TechnologyEvolution | None = None
    ownership_evolution: OwnershipEvolution | None = None
    architecture_evolution: ArchitectureEvolution | None = None
    snapshot_count: int = 0


@dataclass(frozen=True)
class EvolutionStatistics(PlatformResult):
    """Statistical summary of evolution across the organization."""
    organization_id: str = ""
    total_repos_tracked: int = 0
    improving_repos: int = 0
    degrading_repos: int = 0
    stable_repos: int = 0
    avg_improvement: float = 0.0
    metrics_tracked: int = 0


# Part 7: OutcomeHistory and OutcomeEvidence
@dataclass(frozen=True)
class OutcomeEvidence(PlatformResult):
    """Evidence supporting a recommendation outcome classification."""
    outcome_id: str = ""
    before_decision_count: float = 0.0
    after_decision_count: float = 0.0
    before_snapshot_id: str = ""
    after_snapshot_id: str = ""
    explanation: str = ""


@dataclass(frozen=True)
class OutcomeHistory(PlatformResult):
    """History of outcomes for a set of recommendations."""
    organization_id: str = ""
    outcomes: tuple[RecommendationOutcome, ...] = ()
    statistics: OutcomeStatistics | None = None

    @classmethod
    def build(cls, organization_id: str, outcomes: tuple[RecommendationOutcome, ...]) -> "OutcomeHistory":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        stats = OutcomeStatistics.build(organization_id, outcomes)
        return cls(
            identity=generate_id("ohist", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id,
            outcomes=outcomes,
            statistics=stats,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="outcome", engine_version=LEARNING_VERSION),
        )


# Part 9: HistoricalComparison and HistoricalStatistics
@dataclass(frozen=True)
class HistoricalComparison(PlatformResult):
    """Detailed comparison between two points in time."""
    subject_id: str = ""
    from_label: str = ""
    to_label: str = ""
    deltas: tuple[HistoricalDelta, ...] = ()
    improved: int = 0
    declined: int = 0
    unchanged: int = 0

    @classmethod
    def build(cls, subject_id: str, from_snap: Any, to_snap: Any, label_a: str = "before", label_b: str = "after") -> "HistoricalComparison":
        from venruk.platform import generate_id, PlatformScope, platform_version_for, PlatformProvenance
        metrics = ["overall_score", "health_score", "total_entities", "shared_entities", "total_risks", "total_decisions"]
        deltas = tuple(HistoricalDelta.build(subject_id, m, from_snap, to_snap) for m in metrics
                       if hasattr(from_snap, m) or hasattr(to_snap, m))
        improved = sum(1 for d in deltas if d.direction == "improved")
        declined = sum(1 for d in deltas if d.direction == "declined")
        unchanged = sum(1 for d in deltas if d.direction == "unchanged")
        return cls(
            identity=generate_id("hcomp", subject_id, label_a, label_b, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, from_label=label_a, to_label=label_b,
            deltas=deltas, improved=improved, declined=declined, unchanged=unchanged,
            version=platform_version_for("learning", LEARNING_VERSION),
            provenance=PlatformProvenance(engine_name="historical-search", engine_version=LEARNING_VERSION),
        )


@dataclass(frozen=True)
class HistoricalStatistics(PlatformResult):
    """Statistical summary of historical changes for a subject."""
    subject_id: str = ""
    total_snapshots: int = 0
    total_events: int = 0
    date_range_days: float = 0.0
    most_improved_metric: str = ""
    most_declined_metric: str = ""
    avg_health_score: float = 0.0