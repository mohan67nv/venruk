"""GA-9 Completion Tests — all missing components verified."""
from __future__ import annotations
import pytest
from venruk.platform import PlatformResult


# ── Snapshot completion ───────────────────────────────────────────────────────

class TestSnapshotCompletion:
    def test_repository_snapshot(self):
        from venruk.learning.snapshot import RepositorySnapshot
        from types import SimpleNamespace
        d = SimpleNamespace(status="active", domain="payments", scan_count=5)
        s = RepositorySnapshot.capture("repo-1", d)
        assert s.repo_id == "repo-1"
        assert isinstance(s, PlatformResult)

    def test_portfolio_snapshot(self):
        from venruk.learning.snapshot import PortfolioSnapshot
        from types import SimpleNamespace
        p = SimpleNamespace(total_repos=10, active_repos=8, domains=(1, 2), unique_teams=3, total_entities=50)
        s = PortfolioSnapshot.capture("org-1", p)
        assert s.total_repos == 10
        assert isinstance(s, PlatformResult)

    def test_recommendation_snapshot(self):
        from venruk.learning.snapshot import RecommendationSnapshot
        from types import SimpleNamespace
        r = SimpleNamespace(recommendations=[])
        s = RecommendationSnapshot.capture("org-1", r)
        assert s.snapshot_type == "recommendation"
        assert isinstance(s, PlatformResult)

    def test_learning_snapshot(self):
        from venruk.learning.snapshot import LearningSnapshot
        s = LearningSnapshot.build("org-1", (), (), snapshots_analyzed=5)
        assert s.snapshots_analyzed == 5
        assert isinstance(s, PlatformResult)

    def test_filesystem_store_importable(self):
        from venruk.learning.snapshot import FilesystemSnapshotStore
        assert FilesystemSnapshotStore is not None


# ── Timeline completion ───────────────────────────────────────────────────────

class TestTimelineCompletion:
    def test_timeline_range(self):
        from venruk.learning.timeline import TimelineRange
        r = TimelineRange(subject_id="org-1", name="Q1-2025")
        assert r.subject_id == "org-1"

    def test_timeline_query(self):
        from venruk.learning.timeline import TimelineQuery, EventType, TimelineEvent
        q = TimelineQuery(subject_id="org-1", event_types=(EventType.SNAPSHOT.value,))
        e = TimelineEvent.build("org-1", EventType.SNAPSHOT, "test")
        assert q.matches(e)

    def test_checkpoint(self):
        from venruk.learning.timeline import Checkpoint
        c = Checkpoint.build("org-1", "pre-refactor", "snap-123", "before big refactor")
        assert c.name == "pre-refactor"
        assert isinstance(c, PlatformResult)

    def test_epoch(self):
        from venruk.learning.timeline import Epoch
        from datetime import datetime, UTC
        e = Epoch.build("org-1", "Q1-2025", datetime(2025, 1, 1, tzinfo=UTC), datetime(2025, 4, 1, tzinfo=UTC))
        assert e.name == "Q1-2025"

    def test_period(self):
        from venruk.learning.timeline import Period
        p = Period(subject_id="org-1", from_snapshot_id="s1", to_snapshot_id="s2", duration_days=30)
        assert p.duration_days == 30


# ── Learning Session ──────────────────────────────────────────────────────────

class TestLearningSession:
    def test_session_lifecycle(self):
        from venruk.learning.session import LearningSession
        sess = LearningSession("org-1")
        from venruk.learning.snapshot import SnapshotRef
        sess.record_snapshot(SnapshotRef(snapshot_id="s1", snapshot_type="org", subject_id="org-1"))
        sess.record_patterns(3)
        sess.record_trends(5)
        result = sess.finish()
        assert result.patterns_detected == 3
        assert result.trends_computed == 5
        assert len(result.snapshot_refs) == 1
        assert isinstance(result, PlatformResult)

    def test_session_immutable_after_finish(self):
        from venruk.learning.session import LearningSession
        sess = LearningSession("org-1")
        result = sess.finish()
        with pytest.raises(Exception):
            result.patterns_detected = 99

    def test_session_metrics(self):
        from venruk.learning.session import LearningSession
        sess = LearningSession("org-1")
        m = sess.metrics()
        assert m.snapshots_captured == 0

    def test_session_diagnostics(self):
        from venruk.learning.session import LearningSession
        sess = LearningSession("org-1")
        d = sess.diagnostics()
        assert d.organization_id == "org-1"


# ── Pattern completion ────────────────────────────────────────────────────────

class TestPatternCompletion:
    def test_pattern_accumulator(self):
        from venruk.learning.engines import PatternAccumulator
        acc = PatternAccumulator.empty("org-1")
        assert acc.snapshot_count == 0

    def test_pattern_summary(self):
        from venruk.learning.engines import PatternSummary, Pattern, PatternType
        p = Pattern.build("org-1", PatternType.RECURRING_DECISION, 5, "desc")
        summary = PatternSummary.build("org-1", (p,))
        assert summary.total_patterns == 1
        assert isinstance(summary, PlatformResult)

    def test_trend_summary(self):
        from venruk.learning.engines import TrendSummary, Trend
        t = Trend.build("org-1", "health", [5.0, 6.0, 7.0, 8.0])
        summary = TrendSummary.build("org-1", (t,))
        assert summary.total_trends == 1
        assert isinstance(summary, PlatformResult)

    def test_outcome_statistics(self):
        from venruk.learning.engines import OutcomeStatistics, RecommendationOutcome, OutcomeType
        o1 = RecommendationOutcome.build("r1", "T", OutcomeType.ADOPTED)
        o2 = RecommendationOutcome.build("r2", "T", OutcomeType.IGNORED)
        stats = OutcomeStatistics.build("org-1", (o1, o2))
        assert stats.adopted == 1
        assert stats.ignored == 1
        assert isinstance(stats, PlatformResult)

    def test_historical_query(self):
        from venruk.learning.engines import HistoricalQuery
        q = HistoricalQuery(subject_id="org-1", metric="health_score")
        assert q.metric == "health_score"


# ── Recommendation Feedback ───────────────────────────────────────────────────

class TestRecommendationFeedback:
    def test_record_feedback(self):
        from venruk.learning.feedback import RecommendationFeedbackEngine
        engine = RecommendationFeedbackEngine()
        fb = engine.record_feedback("rec-1", "Consolidate Auth", "adopted")
        assert fb.recommendation_id == "rec-1"
        assert isinstance(fb, PlatformResult)

    def test_confidence_improves_with_adoption(self):
        from venruk.learning.feedback import RecommendationFeedbackEngine
        engine = RecommendationFeedbackEngine()
        for _ in range(3):
            engine.record_feedback("rec-1", "T", "adopted")
        adj = engine.adjusted_recommendation("rec-1", "T", 0.8)
        assert adj.adjusted_confidence > 0.8

    def test_confidence_decreases_with_rejection(self):
        from venruk.learning.feedback import RecommendationFeedbackEngine
        engine = RecommendationFeedbackEngine()
        for _ in range(3):
            engine.record_feedback("rec-1", "T", "rejected")
        adj = engine.adjusted_recommendation("rec-1", "T", 0.8)
        assert adj.adjusted_confidence < 0.8

    def test_gen2_rec_immutable(self):
        """Gen2 recommendation objects must never be modified."""
        from venruk.fabric.reasoning import OrganizationDecision, OrganizationDecisionType, OrganizationDecisionPriority
        d = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D", OrganizationDecisionPriority.HIGH,
        )
        # Original is frozen — cannot be modified
        with pytest.raises(Exception):
            d.title = "changed"

    def test_statistics(self):
        from venruk.learning.feedback import RecommendationFeedbackEngine
        engine = RecommendationFeedbackEngine()
        engine.record_feedback("r1", "T1", "adopted")
        engine.record_feedback("r2", "T2", "rejected")
        stats = engine.statistics("org-1")
        assert stats.total_recommendations == 2
        assert isinstance(stats, PlatformResult)


# ── Evidence Graph ────────────────────────────────────────────────────────────

class TestEvidenceGraph:
    def test_add_nodes_and_edges(self):
        from venruk.learning.evidence import EvidenceGraph
        eg = EvidenceGraph("org-1")
        n1 = eg.add_node("snap-1", "snapshot", "First snapshot")
        n2 = eg.add_node("pat-1", "pattern", "Recurring decision")
        e = eg.add_edge("pat-1", "snap-1", "supports")
        assert n1.artifact_type == "snapshot"
        assert e.relationship == "supports"

    def test_trace_evidence_chain(self):
        from venruk.learning.evidence import EvidenceGraph
        eg = EvidenceGraph("org-1")
        eg.add_node("snap-1", "snapshot")
        eg.add_node("pat-1", "pattern")
        eg.add_edge("pat-1", "snap-1", "supports")
        chain = eg.trace("pat-1")
        assert chain.conclusion_id == "pat-1"
        assert isinstance(chain, PlatformResult)

    def test_summary(self):
        from venruk.learning.evidence import EvidenceGraph
        eg = EvidenceGraph("org-1")
        eg.add_node("n1", "snapshot")
        eg.add_node("n2", "pattern")
        summary = eg.summary()
        assert summary.total_nodes == 2
        assert isinstance(summary, PlatformResult)


# ── Snapshot Policy ───────────────────────────────────────────────────────────

class TestSnapshotPolicy:
    def test_default_policy(self):
        from venruk.learning.policy import SnapshotPolicy
        p = SnapshotPolicy.default("org-1")
        assert p.organization_id == "org-1"
        assert p.gdpr.enable_right_to_erasure

    def test_enterprise_saas_policy(self):
        from venruk.learning.policy import SnapshotPolicy
        p = SnapshotPolicy.enterprise_saas("org-1")
        assert p.encryption.enabled

    def test_air_gapped_policy(self):
        from venruk.learning.policy import SnapshotPolicy
        p = SnapshotPolicy.air_gapped("org-1")
        assert not p.encryption.enabled
        assert p.storage.backend == "filesystem"

    def test_gdpr_policy(self):
        from venruk.learning.policy import GDPRPolicy
        g = GDPRPolicy(enable_right_to_erasure=True, erasure_tombstone_retention_days=2555)
        assert g.enable_right_to_erasure


# ── Fabric API completion ─────────────────────────────────────────────────────

class TestFabricAPICompletion:
    def test_learning_health(self):
        from venruk.learning.fabric import LearningFabric
        lf = LearningFabric()
        h = lf.learning_health("org-1")
        assert hasattr(h, "is_healthy")

    def test_learning_dashboard(self):
        from venruk.learning.fabric import LearningFabric
        lf = LearningFabric()
        d = lf.learning_dashboard("org-1")
        assert "health" in d
        assert "summary" in d

    def test_fabric_metrics(self):
        from venruk.learning.fabric import LearningFabric
        lf = LearningFabric()
        m = lf.metrics()
        assert hasattr(m, "total_snapshots")

    def test_fabric_diagnostics(self):
        from venruk.learning.fabric import LearningFabric
        lf = LearningFabric()
        d = lf.diagnostics()
        assert hasattr(d, "total_snapshots")

    def test_feedback_api(self):
        from venruk.learning.fabric import LearningFabric
        lf = LearningFabric()
        fb = lf.feedback("rec-1", "Consolidate Auth", "adopted", "org-1")
        assert isinstance(fb, PlatformResult)