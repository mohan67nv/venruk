"""GA-9 GREEN — Engineering Learning Platform contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC, timedelta

from venruk.platform import PlatformResult
from venruk.learning import (
    InMemorySnapshotStore, LearningRegistry, SnapshotRef,
    OrganizationSnapshot, HealthSnapshot, ReasoningSnapshot,
    KnowledgeSnapshot, RiskSnapshot,
    Timeline, TimelineEvent, TimelineIndex, EventType,
    TrendEngine, TrendDirection, Trend,
    PatternEngine, Pattern,
    EvolutionEngine, EvolutionSummary,
    OutcomeEngine, RecommendationOutcome, OutcomeType, OutcomeSummary,
    HistoricalSearchEngine, HistoricalSearchResult, HistoricalDelta,
    LearningFabric,
)
from venruk.learning.snapshot import _canonical_hash


# ══════════════════════════════════════════════════════════════════════════════
# RC1 T-3: Canonical hash determinism
# ══════════════════════════════════════════════════════════════════════════════

class TestRC1CanonicalHash:
    def test_same_inputs_same_hash(self):
        d1 = {"b": 2, "a": 1, "c": 3}
        d2 = {"c": 3, "a": 1, "b": 2}
        assert _canonical_hash(d1) == _canonical_hash(d2)

    def test_different_inputs_different_hash(self):
        assert _canonical_hash({"a": 1}) != _canonical_hash({"a": 2})

    def test_snapshot_hash_deterministic(self):
        from types import SimpleNamespace
        mock = SimpleNamespace(overall_score=7.5, active_repos=3, dimensions=[])
        s1 = HealthSnapshot.capture("org-1", mock)
        s2 = HealthSnapshot.capture("org-1", mock)
        assert s1.content_hash == s2.content_hash


# ══════════════════════════════════════════════════════════════════════════════
# Snapshot Foundation
# ══════════════════════════════════════════════════════════════════════════════

class TestSnapshotStore:
    def test_in_memory_store_operations(self):
        store = InMemorySnapshotStore()
        from types import SimpleNamespace
        mock = SimpleNamespace(overall_score=7.5, active_repos=3, dimensions=[],
                               overall_label="good")
        snap = HealthSnapshot.capture("org-1", mock)
        ref = store.store(snap)
        assert isinstance(ref, SnapshotRef)
        assert store.exists(snap.snapshot_id)
        retrieved = store.retrieve(snap.snapshot_id)
        assert retrieved.snapshot_id == snap.snapshot_id

    def test_snapshots_frozen(self):
        from types import SimpleNamespace
        mock = SimpleNamespace(overall_score=7.0, active_repos=2, dimensions=[], overall_label="good")
        snap = HealthSnapshot.capture("org-1", mock)
        with pytest.raises(Exception):
            snap.overall_score = 99.0

    def test_snapshot_inherits_platform_result(self):
        from types import SimpleNamespace
        mock = SimpleNamespace(overall_score=7.0, active_repos=2, dimensions=[], overall_label="good")
        snap = HealthSnapshot.capture("org-1", mock)
        assert isinstance(snap, PlatformResult)

    def test_delete_removes_content(self):
        store = InMemorySnapshotStore()
        from types import SimpleNamespace
        snap = HealthSnapshot.capture("org-1", SimpleNamespace(overall_score=5.0, active_repos=1, dimensions=[], overall_label="fair"))
        store.store(snap)
        store.delete(snap.snapshot_id)
        assert not store.exists(snap.snapshot_id)

    def test_gdpr_tombstone(self):
        store = InMemorySnapshotStore()
        from types import SimpleNamespace
        snap = HealthSnapshot.capture("org-1", SimpleNamespace(overall_score=5.0, active_repos=1, dimensions=[], overall_label="fair"))
        store.store(snap)
        store.delete(snap.snapshot_id)
        assert store.retrieve(snap.snapshot_id) is None


class TestLearningRegistry:
    def _make_snap(self, score: float) -> HealthSnapshot:
        from types import SimpleNamespace
        return HealthSnapshot.capture("org-1", SimpleNamespace(
            overall_score=score, active_repos=3, dimensions=[], overall_label="good",
        ))

    def test_record_and_latest(self):
        reg = LearningRegistry()
        s1 = self._make_snap(6.0)
        s2 = self._make_snap(7.5)
        reg.record(s1)
        reg.record(s2)
        latest = reg.latest("org-1")
        assert latest is not None
        assert latest.overall_score == 7.5

    def test_in_range_query(self):
        reg = LearningRegistry()
        import time
        t0 = datetime.now(UTC)
        reg.record(self._make_snap(5.0))
        time.sleep(0.01)
        reg.record(self._make_snap(6.0))
        time.sleep(0.01)
        t1 = datetime.now(UTC)
        snaps = reg.in_range("org-1", t0, t1)
        assert len(snaps) == 2

    def test_count(self):
        reg = LearningRegistry()
        for s in [5.0, 6.0, 7.0]:
            reg.record(self._make_snap(s))
        assert reg.count("org-1") == 3


# ══════════════════════════════════════════════════════════════════════════════
# Timeline
# ══════════════════════════════════════════════════════════════════════════════

class TestTimeline:
    def test_event_frozen(self):
        e = TimelineEvent.build("org-1", EventType.SNAPSHOT, "test")
        with pytest.raises(Exception):
            e.description = "changed"

    def test_timeline_ordering(self):
        idx = TimelineIndex()
        import time
        e1 = TimelineEvent.build("org-1", EventType.SNAPSHOT, "first")
        time.sleep(0.01)
        e2 = TimelineEvent.build("org-1", EventType.HEALTH_CHANGE, "second")
        idx.add(e2)
        idx.add(e1)  # added out of order
        tl = idx.timeline("org-1")
        assert tl.events[0].event_type == EventType.SNAPSHOT.value

    def test_timeline_range_lookup(self):
        idx = TimelineIndex()
        import time
        t0 = datetime.now(UTC)
        for etype in [EventType.SNAPSHOT, EventType.HEALTH_CHANGE, EventType.PATTERN_DETECTED]:
            idx.add(TimelineEvent.build("org-1", etype, etype.value))
            time.sleep(0.01)
        t1 = datetime.now(UTC)
        events = idx.lookup_range("org-1", t0, t1)
        assert len(events) == 3

    def test_timeline_empty(self):
        tl = TimelineIndex().timeline("nonexistent")
        assert tl.is_empty


# ══════════════════════════════════════════════════════════════════════════════
# Trend Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestTrendEngine:
    def test_improving_trend(self):
        engine = TrendEngine()
        t = Trend.build("org-1", "health_score", [5.0, 5.5, 6.0, 6.5, 7.0, 7.5])
        assert t.is_improving

    def test_degrading_trend(self):
        t = Trend.build("org-1", "health_score", [8.0, 7.5, 7.0, 6.5, 6.0, 5.5])
        assert t.is_degrading

    def test_stable_trend(self):
        t = Trend.build("org-1", "health_score", [7.0, 7.0, 7.1, 7.0, 6.9, 7.0])
        assert t.direction == TrendDirection.STABLE.value

    def test_insufficient_data(self):
        t = Trend.build("org-1", "health_score", [7.0])
        assert t.direction == TrendDirection.INSUFFICIENT_DATA.value

    def test_trend_frozen(self):
        t = Trend.build("org-1", "m", [1.0, 2.0])
        with pytest.raises(Exception):
            t.direction = "changed"

    def test_trend_inherits_platform_result(self):
        t = Trend.build("org-1", "m", [1.0, 2.0])
        assert isinstance(t, PlatformResult)

    def test_confidence_grows_with_data(self):
        t_few = Trend.build("org-1", "m", [1.0, 2.0])
        t_many = Trend.build("org-1", "m", [float(i) for i in range(20)])
        assert t_many.confidence.score > t_few.confidence.score


# ══════════════════════════════════════════════════════════════════════════════
# Pattern Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestPatternEngine:
    def _make_snaps_with_high_priority(self, n: int) -> list:
        snaps = []
        for i in range(n):
            from types import SimpleNamespace
            class FakeSnap:
                snapshot_id = f"s{i}"
                subject_id = "org-1"
                produced_at = datetime.now(UTC)
                high_priority_decisions = 3
                total_entities = i * 10 + 10
                total_risks = 2
            snaps.append(FakeSnap())
        return snaps

    def test_pattern_detected_with_enough_data(self):
        engine = PatternEngine()
        snaps = self._make_snaps_with_high_priority(5)
        patterns = engine.detect_patterns(snaps)
        assert len(patterns) >= 1

    def test_no_pattern_below_threshold(self):
        engine = PatternEngine()
        snaps = self._make_snaps_with_high_priority(2)
        patterns = engine.detect_patterns(snaps)
        assert len(patterns) == 0

    def test_pattern_frozen(self):
        from datetime import datetime, UTC
        p = Pattern.build("org-1", __import__("venruk.learning.engines", fromlist=["PatternType"]).PatternType.RECURRING_DECISION,
                          5, "test")
        with pytest.raises(Exception):
            p.occurrences = 99

    def test_pattern_inherits_platform_result(self):
        from venruk.learning.engines import PatternType
        p = Pattern.build("org-1", PatternType.KNOWLEDGE_GROWTH, 4, "test")
        assert isinstance(p, PlatformResult)


# ══════════════════════════════════════════════════════════════════════════════
# Outcome Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestOutcomeEngine:
    def test_record_outcome(self):
        engine = OutcomeEngine()
        outcome = engine.record_outcome(
            "org-1", "rec-1", "Consolidate Auth",
            OutcomeType.ADOPTED, "Team merged services",
        )
        assert outcome.was_adopted

    def test_outcome_frozen(self):
        engine = OutcomeEngine()
        o = engine.record_outcome("org-1", "r1", "T", OutcomeType.ADOPTED)
        with pytest.raises(Exception):
            o.outcome_type = "changed"

    def test_outcome_inherits_platform_result(self):
        engine = OutcomeEngine()
        o = engine.record_outcome("org-1", "r1", "T", OutcomeType.IGNORED)
        assert isinstance(o, PlatformResult)

    def test_summary_adoption_rate(self):
        engine = OutcomeEngine()
        engine.record_outcome("org-1", "r1", "T1", OutcomeType.ADOPTED)
        engine.record_outcome("org-1", "r2", "T2", OutcomeType.ADOPTED)
        engine.record_outcome("org-1", "r3", "T3", OutcomeType.IGNORED)
        summary = engine.summary("org-1")
        assert summary.adopted == 2
        assert summary.ignored == 1
        assert abs(summary.adoption_rate - 2/3) < 0.01

    def test_outcomes_by_org(self):
        engine = OutcomeEngine()
        engine.record_outcome("org-1", "r1", "T", OutcomeType.ADOPTED)
        engine.record_outcome("org-2", "r2", "T", OutcomeType.REJECTED)
        assert len(engine.outcomes("org-1")) == 1
        assert len(engine.outcomes("org-2")) == 1


# ══════════════════════════════════════════════════════════════════════════════
# Historical Search
# ══════════════════════════════════════════════════════════════════════════════

class TestHistoricalSearch:
    def _health_snap(self, score: float) -> HealthSnapshot:
        from types import SimpleNamespace
        return HealthSnapshot.capture("org-1", SimpleNamespace(
            overall_score=score, active_repos=3, dimensions=[], overall_label="good",
        ))

    def test_compare_two_snapshots(self):
        engine = HistoricalSearchEngine()
        s1 = self._health_snap(5.0)
        s2 = self._health_snap(8.0)
        result = engine.compare("org-1", s1, s2, ["overall_score"])
        assert isinstance(result, PlatformResult)
        assert len(result.deltas) == 1
        assert result.deltas[0].delta > 0

    def test_delta_direction(self):
        engine = HistoricalSearchEngine()
        s1 = self._health_snap(8.0)
        s2 = self._health_snap(5.0)
        result = engine.compare("org-1", s1, s2, ["overall_score"])
        assert result.deltas[0].direction == "declined"

    def test_what_changed_filters_zero_delta(self):
        engine = HistoricalSearchEngine()
        s1 = self._health_snap(7.0)
        s2 = self._health_snap(7.0)
        changes = engine.what_changed("org-1", [s1, s2], "overall_score")
        assert len(changes) == 0


# ══════════════════════════════════════════════════════════════════════════════
# LearningFabric — integration
# ══════════════════════════════════════════════════════════════════════════════

class TestLearningFabric:
    def _fabric_with_data(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        from venruk.fabric.descriptor import RepositoryDescriptor
        from venruk.intelligence.memory.memory import RepositoryMemory
        from venruk.intelligence.memory.store import InMemoryStore
        from venruk.intelligence.memory.identity import StableEntityIdentity
        gen2 = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        for i in range(3):
            rid = f"r{i}"
            gen2.register_repository(RepositoryDescriptor.build(rid, f"Repo {i}", domain="eng", team=f"t{i}", status="active"))
            mem = RepositoryMemory(rid, InMemoryStore())
            ident = StableEntityIdentity.build("module", "AuthService")
            mem._graph.add_node(ident, f"s{i}", datetime.now(UTC))
            mem._index.add_node(mem._graph.node(ident.canonical_id))
            gen2.notify_scan_complete(rid, f"scan-{i}", memory=mem)
        return gen2

    def test_snapshot_now(self):
        gen2 = self._fabric_with_data()
        lf = LearningFabric()
        ref = lf.snapshot_now(gen2, "acme")
        assert ref.snapshot_id.startswith("osnap.")

    def test_multiple_snapshots_build_history(self):
        import time
        gen2 = self._fabric_with_data()
        lf = LearningFabric()
        for _ in range(3):
            lf.snapshot_now(gen2, "acme")
            time.sleep(0.01)
        assert lf._registry.count("acme") == 3

    def test_timeline_has_events(self):
        gen2 = self._fabric_with_data()
        lf = LearningFabric()
        lf.snapshot_now(gen2, "acme")
        tl = lf.timeline("acme")
        assert tl.event_count >= 1

    def test_outcome_recording(self):
        lf = LearningFabric()
        lf.record_outcome("acme", "rec-1", "Consolidate Auth", "adopted")
        outcomes = lf.outcomes("acme")
        assert len(outcomes) == 1
        assert outcomes[0].was_adopted

    def test_learning_summary(self):
        gen2 = self._fabric_with_data()
        lf = LearningFabric()
        lf.snapshot_now(gen2, "acme")
        summary = lf.learning_summary("acme")
        assert "snapshots_captured" in summary
        assert summary["snapshots_captured"] >= 1

    def test_trends_after_multiple_snapshots(self):
        import time
        gen2 = self._fabric_with_data()
        lf = LearningFabric()
        for _ in range(5):
            lf.snapshot_now(gen2, "acme")
            time.sleep(0.01)
        trends = lf.trends("acme")
        assert isinstance(trends, tuple)