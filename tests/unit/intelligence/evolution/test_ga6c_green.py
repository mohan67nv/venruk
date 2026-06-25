"""GA-6C GREEN contract tests — Engineering Evolution Intelligence."""
from __future__ import annotations
import dataclasses
from datetime import UTC, datetime, timedelta
import pytest

from venruk.intelligence.evolution.models import (
    EVOLUTION_VERSION, TrendDirection, TrendConfidence, TrendEvidence,
    RepositoryTrend, EvolutionSnapshot, EvolutionDelta, EvolutionMetrics,
    RepositoryEvolution, EVOLUTION_DIMENSIONS,
)
from venruk.intelligence.evolution.diff import compute_delta, snapshot_from_platform
from venruk.intelligence.evolution.diagnostics import EvolutionDiagnostics
from venruk.intelligence.evolution.metrics import EvolutionMetrics as MetricsAlias
from venruk.intelligence.evolution.engine import EvolutionEngine


# ── Helpers ────────────────────────────────────────────────────────────────────

def _ts(days_ago: float = 0.0) -> datetime:
    return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=days_ago)

def _snap(scan_id: str, days_ago: float = 0.0, **kw) -> EvolutionSnapshot:
    defaults = dict(
        health_score=0.6,
        testing_maturity=0.5,
        security_maturity=0.6,
        documentation_maturity=0.4,
        owner_concentration=0.4,
        decision_count=2,
        high_priority_decision_count=1,
    )
    defaults.update(kw)
    return EvolutionSnapshot.build(scan_id=scan_id, captured_at=_ts(days_ago), **defaults)

def _weak_dna():
    from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore, OwnershipShare
    return RepositoryDNA(
        scan_id="scan-test",
        testing_maturity=MaturityScore(0.05, "minimal"),
        security_maturity=MaturityScore(0.10, "minimal"),
        documentation_maturity=MaturityScore(0.05, "minimal"),
        repository_health_score=2.0,
        ownership_distribution=(OwnershipShare("alice", 90, 0.90),),
    )


# ── TrendDirection ─────────────────────────────────────────────────────────────

class TestTrendDirection:
    def test_improving_is_positive(self):
        assert TrendDirection.IMPROVING.is_positive

    def test_degrading_needs_attention(self):
        assert TrendDirection.DEGRADING.needs_attention

    def test_unstable_needs_attention(self):
        assert TrendDirection.UNSTABLE.needs_attention

    def test_stable_not_negative(self):
        assert not TrendDirection.STABLE.is_negative


# ── TrendConfidence ────────────────────────────────────────────────────────────

class TestTrendConfidence:
    def test_frozen(self):
        c = TrendConfidence.from_snapshots(3)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            c.score = 0.5  # type: ignore[misc]

    def test_insufficient_below_2(self):
        c = TrendConfidence.from_snapshots(1)
        assert c.level == "insufficient_data"

    def test_low_confidence_two_snapshots(self):
        c = TrendConfidence.from_snapshots(2, is_consistent=True)
        assert c.level == "low"

    def test_medium_confidence_three(self):
        c = TrendConfidence.from_snapshots(3, is_consistent=True)
        assert c.level == "medium"

    def test_high_confidence_four_plus(self):
        c = TrendConfidence.from_snapshots(4, is_consistent=True)
        assert c.level == "high"

    def test_inconsistent_reduces_confidence(self):
        c_consistent = TrendConfidence.from_snapshots(3, True)
        c_inconsistent = TrendConfidence.from_snapshots(3, False)
        assert c_consistent.score > c_inconsistent.score

    def test_validation_rejects_over_1(self):
        with pytest.raises(ValueError):
            TrendConfidence(1.5, "high", 3)


# ── TrendEvidence ──────────────────────────────────────────────────────────────

class TestTrendEvidence:
    def test_frozen(self):
        ev = TrendEvidence.build("dimension_delta", "snap1", "health", "+0.05")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "x"  # type: ignore[misc]

    def test_deterministic_id(self):
        ev1 = TrendEvidence.build("dimension_delta", "snap1", "health", "+0.05")
        ev2 = TrendEvidence.build("dimension_delta", "snap1", "health", "+0.05")
        assert ev1.evidence_id == ev2.evidence_id

    def test_different_inputs_differ(self):
        ev1 = TrendEvidence.build("dimension_delta", "snap1", "health", "+0.05")
        ev2 = TrendEvidence.build("dimension_delta", "snap1", "health", "+0.10")
        assert ev1.evidence_id != ev2.evidence_id


# ── RepositoryTrend ────────────────────────────────────────────────────────────

class TestRepositoryTrend:
    def _trend(self, direction=TrendDirection.IMPROVING):
        return RepositoryTrend.build(
            "health", direction,
            0.15,
            TrendConfidence.from_snapshots(3),
            "Health improved.",
        )

    def test_frozen(self):
        t = self._trend()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            t.direction = TrendDirection.DEGRADING  # type: ignore[misc]

    def test_needs_attention_degrading(self):
        assert self._trend(TrendDirection.DEGRADING).needs_attention

    def test_not_needs_attention_improving(self):
        t = self._trend(TrendDirection.IMPROVING)
        assert not t.needs_attention or t.confidence.score < 0.5

    def test_deterministic_id(self):
        t1 = RepositoryTrend.build("health", TrendDirection.IMPROVING, 0.1,
                                    TrendConfidence.from_snapshots(2), "D")
        t2 = RepositoryTrend.build("health", TrendDirection.IMPROVING, 0.1,
                                    TrendConfidence.from_snapshots(2), "D")
        assert t1.trend_id == t2.trend_id

    def test_version(self):
        assert self._trend().evolution_version == EVOLUTION_VERSION


# ── EvolutionSnapshot ──────────────────────────────────────────────────────────

class TestEvolutionSnapshot:
    def test_frozen(self):
        s = _snap("s1")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            s.health_score = 0.9  # type: ignore[misc]

    def test_deterministic_id(self):
        ts = _ts(0)
        s1 = EvolutionSnapshot.build("scan-1", ts, health_score=0.5)
        s2 = EvolutionSnapshot.build("scan-1", ts, health_score=0.5)
        assert s1.snapshot_id == s2.snapshot_id

    def test_different_timestamps_differ(self):
        s1 = EvolutionSnapshot.build("s", _ts(0))
        s2 = EvolutionSnapshot.build("s", _ts(1))
        assert s1.snapshot_id != s2.snapshot_id

    def test_composite_maturity(self):
        s = EvolutionSnapshot.build("s", _ts(), testing_maturity=0.6,
                                    security_maturity=0.8, documentation_maturity=0.4)
        assert abs(s.composite_maturity - 0.6) < 0.001

    def test_version(self):
        assert _snap("s1").evolution_version == EVOLUTION_VERSION


# ── EvolutionDelta ─────────────────────────────────────────────────────────────

class TestEvolutionDelta:
    def test_frozen(self):
        d = compute_delta(_snap("s1", 0), _snap("s2", 1))
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.delta_health_score = 0.5  # type: ignore[misc]

    def test_positive_delta_when_improved(self):
        old = _snap("s1", 0, health_score=0.5)
        new = _snap("s2", 1, health_score=0.7)
        d = compute_delta(old, new)
        assert d.delta_health_score == pytest.approx(0.2)

    def test_health_improved_property(self):
        old = _snap("s1", 0, health_score=0.5)
        new = _snap("s2", 1, health_score=0.7)
        assert compute_delta(old, new).health_improved

    def test_health_degraded_property(self):
        old = _snap("s1", 0, health_score=0.7)
        new = _snap("s2", 1, health_score=0.5)
        assert compute_delta(old, new).health_degraded

    def test_period_days(self):
        old = _snap("s1", 0)
        new = _snap("s2", 7)
        d = compute_delta(old, new)
        assert abs(d.period_days - 7.0) < 0.1

    def test_new_decision_types(self):
        old = _snap("s1", 0, decision_types=("testing_recommendation",))
        new = _snap("s2", 1, decision_types=("testing_recommendation", "security_recommendation"))
        d = compute_delta(old, new)
        assert "security_recommendation" in d.new_decision_types

    def test_resolved_decision_types(self):
        old = _snap("s1", 0, decision_types=("testing_recommendation", "security_recommendation"))
        new = _snap("s2", 1, decision_types=("testing_recommendation",))
        d = compute_delta(old, new)
        assert "security_recommendation" in d.resolved_decision_types

    def test_overall_improvement_score_positive(self):
        old = _snap("s1", 0, health_score=0.5, testing_maturity=0.2)
        new = _snap("s2", 1, health_score=0.7, testing_maturity=0.5)
        d = compute_delta(old, new)
        assert d.overall_improvement_score > 0


# ── snapshot_from_platform ─────────────────────────────────────────────────────

class TestSnapshotFromPlatform:
    def test_builds_from_dna_only(self):
        dna = _weak_dna()
        snap = snapshot_from_platform("scan-1", _ts(), dna=dna)
        assert snap.health_score == pytest.approx(0.2)  # 2.0/10
        assert snap.security_maturity == pytest.approx(0.10)
        assert snap.owner_concentration == pytest.approx(0.90)

    def test_builds_from_reasoning_result(self):
        from venruk.intelligence.reasoning.engine import ReasoningEngine
        from venruk.intelligence.knowledge.engine import KnowledgeEngine
        dna = _weak_dna()
        eng = KnowledgeEngine()
        ctx = eng.build_context("s", eng.create_registry())
        rr = ReasoningEngine().reason(ctx, dna)
        snap = snapshot_from_platform("scan-1", _ts(), dna=dna, reasoning_result=rr)
        assert snap.decision_count == len(rr.decisions)
        assert snap.high_priority_decision_count == len(rr.high_priority_decisions)

    def test_builds_from_correlation_result(self):
        from venruk.intelligence.reasoning.engine import ReasoningEngine
        from venruk.intelligence.correlation.engine import CorrelationEngine
        from venruk.intelligence.knowledge.engine import KnowledgeEngine
        dna = _weak_dna()
        eng = KnowledgeEngine()
        ctx = eng.build_context("s", eng.create_registry())
        decisions = ReasoningEngine().reason(ctx, dna).decisions
        cr = CorrelationEngine().correlate(ctx, dna, decisions)
        snap = snapshot_from_platform("scan-1", _ts(), dna=dna, correlation_result=cr)
        assert snap.correlation_count == cr.correlation_count

    def test_defaults_with_no_platform_data(self):
        snap = snapshot_from_platform("scan-empty", _ts())
        assert snap.health_score == 0.0
        assert snap.decision_count == 0


# ── EvolutionEngine ────────────────────────────────────────────────────────────

class TestEvolutionEngine:
    def test_instantiable(self):
        assert EvolutionEngine() is not None

    def test_version_constant(self):
        assert EvolutionEngine.EVOLUTION_VERSION == "evolution/1.0"

    def test_empty_list_returns_empty_evolution(self):
        result = EvolutionEngine().analyze([])
        assert result.is_insufficient_data

    def test_single_snapshot_insufficient(self):
        result = EvolutionEngine().analyze([_snap("s1")])
        assert result.is_insufficient_data

    def test_two_snapshots_produces_result(self):
        result = EvolutionEngine().analyze([_snap("s1", 0), _snap("s2", 7)])
        assert not result.is_insufficient_data

    def test_sorts_by_timestamp(self):
        s_new = _snap("s2", 7)
        s_old = _snap("s1", 0)
        result = EvolutionEngine().analyze([s_new, s_old])
        assert result.snapshots[0].scan_id == "s1"
        assert result.snapshots[-1].scan_id == "s2"

    def test_deltas_count(self):
        snaps = [_snap(f"s{i}", i * 7) for i in range(4)]
        result = EvolutionEngine().analyze(snaps)
        assert len(result.deltas) == 3

    def test_trends_produced_for_all_dimensions(self):
        snaps = [_snap("s1", 0), _snap("s2", 7)]
        result = EvolutionEngine().analyze(snaps)
        assert len(result.trends) == len(EVOLUTION_DIMENSIONS)

    def test_improving_health_trend(self):
        old = _snap("s1", 0, health_score=0.4)
        new = _snap("s2", 7, health_score=0.7)
        result = EvolutionEngine().analyze([old, new])
        health_trend = next(t for t in result.trends if t.dimension == "health")
        assert health_trend.direction == TrendDirection.IMPROVING

    def test_degrading_security_trend(self):
        old = _snap("s1", 0, security_maturity=0.8)
        new = _snap("s2", 7, security_maturity=0.4)
        result = EvolutionEngine().analyze([old, new])
        sec_trend = next(t for t in result.trends if t.dimension == "security")
        assert sec_trend.direction == TrendDirection.DEGRADING

    def test_stable_trend_when_no_change(self):
        old = _snap("s1", 0, testing_maturity=0.5)
        new = _snap("s2", 7, testing_maturity=0.5)
        result = EvolutionEngine().analyze([old, new])
        test_trend = next(t for t in result.trends if t.dimension == "testing")
        assert test_trend.direction == TrendDirection.STABLE

    def test_unstable_trend(self):
        s1 = _snap("s1", 0, documentation_maturity=0.3)
        s2 = _snap("s2", 7, documentation_maturity=0.6)
        s3 = _snap("s3", 14, documentation_maturity=0.2)
        result = EvolutionEngine().analyze([s1, s2, s3])
        doc_trend = next(t for t in result.trends if t.dimension == "documentation")
        assert doc_trend.direction == TrendDirection.UNSTABLE

    def test_metrics_snapshots_count(self):
        snaps = [_snap(f"s{i}", i * 7) for i in range(3)]
        result = EvolutionEngine().analyze(snaps)
        assert result.metrics.snapshots_analyzed == 3

    def test_metrics_timing_set(self):
        result = EvolutionEngine().analyze([_snap("s1", 0), _snap("s2", 7)])
        assert result.metrics.evolution_time_ms >= 0.0

    def test_metrics_period_days(self):
        old = _snap("s1", 0)
        new = _snap("s2", 30)
        result = EvolutionEngine().analyze([old, new])
        assert abs(result.metrics.period_days - 30.0) < 1.0

    def test_produced_at_set(self):
        result = EvolutionEngine().analyze([_snap("s1", 0), _snap("s2", 7)])
        assert result.produced_at is not None

    def test_deterministic_evolution_id(self):
        snaps = [_snap("s1", 0), _snap("s2", 7)]
        r1 = EvolutionEngine().analyze(snaps)
        r2 = EvolutionEngine().analyze(snaps)
        assert r1.evolution_id == r2.evolution_id

    def test_baseline_and_latest(self):
        old = _snap("s1", 0)
        new = _snap("s2", 7)
        result = EvolutionEngine().analyze([old, new])
        assert result.baseline_snapshot.scan_id == "s1"
        assert result.latest_snapshot.scan_id == "s2"


# ── Recurring issue detection ──────────────────────────────────────────────────

class TestRecurringIssues:
    def test_recurring_decision_type(self):
        types = ("testing_recommendation",)
        snaps = [
            _snap("s1", 0, decision_types=types),
            _snap("s2", 7, decision_types=types),
            _snap("s3", 14, decision_types=types),
        ]
        result = EvolutionEngine().analyze(snaps)
        assert result.metrics.recurring_issues_detected >= 1

    def test_no_recurring_when_resolved(self):
        snaps = [
            _snap("s1", 0, decision_types=("testing_recommendation",)),
            _snap("s2", 7, decision_types=()),
        ]
        result = EvolutionEngine().analyze(snaps)
        # No common types across both snapshots
        assert result.metrics.recurring_issues_detected == 0


# ── RepositoryEvolution properties ────────────────────────────────────────────

class TestRepositoryEvolution:
    def _evo(self):
        return EvolutionEngine().analyze([_snap("s1", 0), _snap("s2", 7)])

    def test_frozen(self):
        r = self._evo()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            r.evolution_version = "x"  # type: ignore[misc]

    def test_improving_trends_filter(self):
        old = _snap("s1", 0, health_score=0.3)
        new = _snap("s2", 7, health_score=0.8)
        result = EvolutionEngine().analyze([old, new])
        assert len(result.improving_trends) >= 1

    def test_degrading_trends_filter(self):
        old = _snap("s1", 0, security_maturity=0.9)
        new = _snap("s2", 7, security_maturity=0.3)
        result = EvolutionEngine().analyze([old, new])
        assert len(result.degrading_trends) >= 1

    def test_summary_contains_snapshot_count(self):
        r = self._evo()
        assert "2" in r.summary()

    def test_version(self):
        assert self._evo().evolution_version == EVOLUTION_VERSION


# ── EvolutionDiagnostics ───────────────────────────────────────────────────────

class TestEvolutionDiagnostics:
    def test_frozen(self):
        d = EvolutionDiagnostics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.warnings = ("x",)  # type: ignore[misc]

    def test_is_complete_no_errors(self):
        assert EvolutionDiagnostics().is_complete

    def test_not_complete_with_errors(self):
        assert not EvolutionDiagnostics(errors=("e",)).is_complete

    def test_coverage_zero_when_no_analyzed(self):
        assert EvolutionDiagnostics().coverage == 0.0


# ── End-to-end integration ─────────────────────────────────────────────────────

class TestE2EEvolution:
    def test_full_pipeline_from_platform(self):
        """Build two snapshots from real platform outputs and analyze them."""
        from venruk.intelligence.reasoning.engine import ReasoningEngine
        from venruk.intelligence.correlation.engine import CorrelationEngine
        from venruk.intelligence.knowledge.engine import KnowledgeEngine
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore, OwnershipShare

        # Scan 1 — weak state
        dna1 = _weak_dna()
        eng = KnowledgeEngine()
        ctx = eng.build_context("s", eng.create_registry())
        rr1 = ReasoningEngine().reason(ctx, dna1)
        cr1 = CorrelationEngine().correlate(ctx, dna1, rr1.decisions)
        snap1 = snapshot_from_platform("scan-1", _ts(0), dna=dna1,
                                       reasoning_result=rr1, correlation_result=cr1)

        # Scan 2 — improved state
        dna2 = RepositoryDNA(
            scan_id="scan-2",
            testing_maturity=MaturityScore(0.45, "moderate"),
            security_maturity=MaturityScore(0.55, "moderate"),
            documentation_maturity=MaturityScore(0.35, "low"),
            repository_health_score=5.5,
            ownership_distribution=(OwnershipShare("alice", 60, 0.60),),
        )
        rr2 = ReasoningEngine().reason(ctx, dna2)
        cr2 = CorrelationEngine().correlate(ctx, dna2, rr2.decisions)
        snap2 = snapshot_from_platform("scan-2", _ts(30), dna=dna2,
                                       reasoning_result=rr2, correlation_result=cr2)

        result = EvolutionEngine().analyze([snap1, snap2])

        assert result.snapshot_count == 2
        assert len(result.deltas) == 1
        assert len(result.trends) == len(EVOLUTION_DIMENSIONS)
        # All metrics improved → health, security, testing, docs should be improving
        health_trend = next(t for t in result.trends if t.dimension == "health")
        assert health_trend.direction == TrendDirection.IMPROVING
        assert result.metrics.period_days == pytest.approx(30.0, abs=1.0)
