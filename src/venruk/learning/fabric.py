"""GA-9 LearningFabric — Generation 3 public entry point.

Consumes Gen2 Fabric outputs. Never modifies Gen1 or Gen2.
Orchestrates snapshots, timeline, patterns, trends, evolution, outcomes.
"""
from __future__ import annotations

from typing import Any

from venruk.platform import PlatformResult, PlatformScope
from venruk.learning.snapshot import (
    InMemorySnapshotStore, LearningRegistry, SnapshotStore,
    OrganizationSnapshot, HealthSnapshot, ReasoningSnapshot,
    KnowledgeSnapshot, RiskSnapshot, SnapshotRef,
)
from venruk.learning.timeline import TimelineIndex, Timeline, TimelineEvent, EventType
from venruk.learning.engines import (
    TrendEngine, PatternEngine, EvolutionEngine,
    OutcomeEngine, HistoricalSearchEngine,
    Trend, Pattern, EvolutionSummary, RecommendationOutcome,
    OutcomeType, OutcomeSummary, HistoricalSearchResult,
)


class LearningFabric:
    """Generation 3 entry point for the Engineering Learning Platform.

    Consumes Gen2 Fabric to produce snapshots.
    All intelligence derived deterministically from snapshot history.

    Usage
    -----
    lf = LearningFabric()
    snap_ref = lf.snapshot_now(gen2_fabric)    # capture current state
    patterns = lf.patterns("org-1")            # detect recurring patterns
    trends = lf.trends("org-1")                # compute trends
    tl = lf.timeline("org-1")                  # full event timeline
    result = lf.historical_search("org-1", metric="health_score")
    """

    def __init__(
        self,
        store: SnapshotStore | None = None,
    ) -> None:
        self._store = store or InMemorySnapshotStore()
        self._registry = LearningRegistry(self._store)
        self._timeline_index = TimelineIndex()
        self._outcome_engine = OutcomeEngine()
        self._trend_engine = TrendEngine()
        self._pattern_engine = PatternEngine()
        self._evolution_engine = EvolutionEngine()
        self._historical_engine = HistoricalSearchEngine()

    # ── Snapshot API ──────────────────────────────────────────────────────────

    def snapshot_now(self, gen2_fabric: Any, organization_id: str = "") -> SnapshotRef:
        """Capture a complete organization snapshot from the current Gen2 state.

        Takes an EngineeringIntelligenceFabric and calls its intelligence APIs
        to produce immutable, SHA-256-chained snapshots.
        """
        org_id = organization_id or getattr(getattr(gen2_fabric, "_config", None), "organization_id", "unknown")
        previous = self._registry.latest(org_id)
        previous_id = previous.snapshot_id if previous else ""

        # Capture each dimension
        try:
            health = gen2_fabric.organization_health_report()
        except Exception:
            health = None
        try:
            knowledge = gen2_fabric.organization_knowledge()
        except Exception:
            knowledge = None
        try:
            reasoning = gen2_fabric.organization_reasoning()
        except Exception:
            reasoning = None
        try:
            risks = gen2_fabric.organization_risks()
        except Exception:
            risks = None

        # Build org snapshot
        org_snap = OrganizationSnapshot.capture(
            org_id, health or object(), knowledge or object(),
            reasoning or object(), risks or object(), previous_id,
        )
        ref = self._registry.record(org_snap)

        # Record in timeline
        self._timeline_index.add(TimelineEvent.build(
            org_id, EventType.SNAPSHOT,
            f"Organization snapshot captured",
            snapshot_ref=ref,
        ))
        return ref

    def latest_snapshot(self, subject_id: str) -> Any | None:
        return self._registry.latest(subject_id)

    def snapshots(
        self, subject_id: str, from_ts: Any = None, to_ts: Any = None
    ) -> tuple[Any, ...]:
        from datetime import timedelta
        import datetime as dt
        now = dt.datetime.now(dt.UTC)
        f = from_ts or (now - timedelta(days=365))
        t = to_ts or now
        return self._registry.in_range(subject_id, f, t)

    # ── Timeline API ──────────────────────────────────────────────────────────

    def timeline(self, subject_id: str) -> Timeline:
        return self._timeline_index.timeline(subject_id)

    # ── Pattern API ───────────────────────────────────────────────────────────

    def patterns(self, subject_id: str) -> tuple[Pattern, ...]:
        from datetime import timedelta
        import datetime as dt
        snaps = list(self._registry.in_range(
            subject_id,
            dt.datetime.now(dt.UTC) - timedelta(days=3650),
            dt.datetime.now(dt.UTC),
        ))
        if not snaps:
            return ()
        return self._pattern_engine.detect_patterns(snaps)

    # ── Trend API ─────────────────────────────────────────────────────────────

    def trends(self, subject_id: str) -> tuple[Trend, ...]:
        from datetime import timedelta
        import datetime as dt
        snaps = list(self._registry.in_range(
            subject_id,
            dt.datetime.now(dt.UTC) - timedelta(days=3650),
            dt.datetime.now(dt.UTC),
        ))
        return self._trend_engine.compute_trends(snaps)

    # ── Evolution API ─────────────────────────────────────────────────────────

    def evolution(self, subject_id: str) -> tuple[EvolutionSummary, ...]:
        from datetime import timedelta
        import datetime as dt
        snaps = list(self._registry.in_range(
            subject_id,
            dt.datetime.now(dt.UTC) - timedelta(days=3650),
            dt.datetime.now(dt.UTC),
        ))
        return self._evolution_engine.evolution(subject_id, snaps)

    # ── Outcomes API ─────────────────────────────────────────────────────────

    def record_outcome(
        self,
        organization_id: str,
        recommendation_id: str,
        recommendation_title: str,
        outcome_type: str,
        evidence: str = "",
    ) -> RecommendationOutcome:
        return self._outcome_engine.record_outcome(
            organization_id, recommendation_id, recommendation_title,
            OutcomeType(outcome_type), evidence,
        )

    def outcomes(self, organization_id: str = "") -> tuple[RecommendationOutcome, ...]:
        return self._outcome_engine.outcomes(organization_id)

    def outcome_summary(self, organization_id: str) -> OutcomeSummary:
        return self._outcome_engine.summary(organization_id)

    # ── Historical search ─────────────────────────────────────────────────────

    def historical_search(
        self, subject_id: str, metric: str = "health_score"
    ) -> HistoricalSearchResult:
        from datetime import timedelta
        import datetime as dt
        snaps = list(self._registry.in_range(
            subject_id,
            dt.datetime.now(dt.UTC) - timedelta(days=3650),
            dt.datetime.now(dt.UTC),
        ))
        if len(snaps) < 2:
            return HistoricalSearchResult(
                identity=f"hsearch.empty",
                query=f"historical_search({subject_id}, {metric})",
                subject_id=subject_id,
                snapshots_searched=len(snaps),
                summary="Insufficient snapshots for comparison",
            )
        return self._historical_engine.compare(subject_id, snaps[0], snaps[-1], [metric])

    # ── Summary / Dashboard ───────────────────────────────────────────────────

    def learning_summary(self, subject_id: str) -> dict[str, Any]:
        """Learning summary for the given subject."""
        snap_count = self._registry.count(subject_id)
        trends = self.trends(subject_id)
        patterns = self.patterns(subject_id)
        improving = sum(1 for t in trends if t.is_improving)
        degrading = sum(1 for t in trends if t.is_degrading)
        return {
            "subject_id": subject_id,
            "snapshots_captured": snap_count,
            "trends": len(trends),
            "improving_trends": improving,
            "degrading_trends": degrading,
            "patterns_detected": len(patterns),
        }

    def learning_statistics(self) -> dict[str, Any]:
        """Platform-wide learning statistics."""
        return {
            "total_snapshots": getattr(self._store, "size", 0),
        }