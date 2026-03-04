"""GA-6B GREEN contract tests — Multi-Signal Correlation Engine."""
from __future__ import annotations
import dataclasses
import pytest
from venruk.intelligence.correlation.models import (
    CORRELATION_VERSION, CorrelationType, CorrelationEvidence, Correlation,
    RootCause, RootCauseCluster, InitiativePriority, InitiativeImpact,
    EngineeringInitiative, CorrelationMetrics, CorrelationResult,
)
from venruk.intelligence.correlation.strategies import (
    CorrelationStrategy, DEFAULT_STRATEGIES,
    BusFactorSecurityStrategy, TechnicalDebtClusterStrategy,
    ArchitecturalRiskStrategy, ComplianceRiskStrategy, SystemicRiskStrategy,
    SECURITY_OWNER_RISK_THRESHOLD, TESTING_DEBT_THRESHOLD,
)
from venruk.intelligence.correlation.engine import CorrelationEngine
from venruk.intelligence.knowledge.engine import KnowledgeEngine
from venruk.intelligence.knowledge.observation import KnowledgeObservation
from venruk.intelligence.reasoning.engine import ReasoningEngine


# ── Test helpers ───────────────────────────────────────────────────────────────

def _ctx(observations=None):
    engine = KnowledgeEngine()
    reg = engine.create_registry()
    if observations:
        for obs in observations:
            reg.register_observation(obs)
    return engine.build_context("scan-test", reg)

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

def _strong_dna():
    from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore, OwnershipShare
    return RepositoryDNA(
        scan_id="scan-test",
        testing_maturity=MaturityScore(0.8, "strong"),
        security_maturity=MaturityScore(0.9, "strong"),
        documentation_maturity=MaturityScore(0.7, "strong"),
        repository_health_score=8.0,
        ownership_distribution=(
            OwnershipShare("alice", 50, 0.50),
            OwnershipShare("bob", 50, 0.50),
        ),
    )

def _decisions(dna):
    ctx = _ctx()
    return ReasoningEngine().reason(ctx, dna).decisions


# ── CorrelationType ────────────────────────────────────────────────────────────

class TestCorrelationType:
    def test_security_concentration(self):
        assert CorrelationType.SECURITY_CONCENTRATION.value == "security_concentration"

    def test_compliance_risk(self):
        assert CorrelationType.COMPLIANCE_RISK.value == "compliance_risk"

    def test_systemic_risk(self):
        assert CorrelationType.SYSTEMIC_RISK.value == "systemic_risk"

    def test_unknown_forward_compat(self):
        assert CorrelationType.UNKNOWN.value == "unknown"


# ── InitiativePriority ─────────────────────────────────────────────────────────

class TestInitiativePriority:
    def test_critical_gt_high(self):
        assert InitiativePriority.CRITICAL > InitiativePriority.HIGH

    def test_numeric_critical(self):
        assert InitiativePriority.CRITICAL.numeric == 4

    def test_low_lt_medium(self):
        assert InitiativePriority.LOW < InitiativePriority.MEDIUM


# ── CorrelationEvidence ────────────────────────────────────────────────────────

class TestCorrelationEvidence:
    def test_frozen(self):
        ev = CorrelationEvidence.build("t", "r", "v")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "x"  # type: ignore[misc]

    def test_deterministic_id(self):
        ev1 = CorrelationEvidence.build("t", "r", "v")
        ev2 = CorrelationEvidence.build("t", "r", "v")
        assert ev1.evidence_id == ev2.evidence_id

    def test_different_inputs_differ(self):
        assert CorrelationEvidence.build("t", "r", "v1").evidence_id != \
               CorrelationEvidence.build("t", "r", "v2").evidence_id

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            CorrelationEvidence("e", "t", "r", "v", confidence=2.0)


# ── Correlation ────────────────────────────────────────────────────────────────

class TestCorrelation:
    def test_frozen(self):
        c = Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.8)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            c.title = "x"  # type: ignore[misc]

    def test_deterministic_id(self):
        c1 = Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.8, "s1")
        c2 = Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.8, "s1")
        assert c1.correlation_id == c2.correlation_id

    def test_is_high_confidence(self):
        assert Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.9).is_high_confidence
        assert not Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.5).is_high_confidence

    def test_signal_count(self):
        ev = CorrelationEvidence.build("t", "r", "v")
        c = Correlation.build(CorrelationType.SYSTEMIC_RISK, "T", "D", 0.8, signals=(ev,))
        assert c.signal_count == 1

    def test_version(self):
        c = Correlation.build(CorrelationType.UNKNOWN, "T", "D", 0.5)
        assert c.correlation_version == CORRELATION_VERSION

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            Correlation("id", CorrelationType.UNKNOWN, "T", "D", 1.5)


# ── RootCause ──────────────────────────────────────────────────────────────────

class TestRootCause:
    def test_frozen(self):
        rc = RootCause.build("T", "D")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            rc.title = "x"  # type: ignore[misc]

    def test_deterministic_id(self):
        rc1 = RootCause.build("T", "D")
        rc2 = RootCause.build("T", "D")
        assert rc1.root_cause_id == rc2.root_cause_id

    def test_invalid_severity(self):
        with pytest.raises(ValueError):
            RootCause.build("T", "D", severity="extreme")

    def test_valid_severity_critical(self):
        rc = RootCause.build("T", "D", severity="critical")
        assert rc.severity == "critical"

    def test_version(self):
        assert RootCause.build("T", "D").correlation_version == CORRELATION_VERSION


# ── RootCauseCluster ───────────────────────────────────────────────────────────

class TestRootCauseCluster:
    def test_frozen(self):
        cls = RootCauseCluster.build("T", "D")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            cls.title = "x"  # type: ignore[misc]

    def test_root_cause_count(self):
        cls = RootCauseCluster.build("T", "D", root_cause_ids=("r1", "r2"))
        assert cls.root_cause_count == 2

    def test_deterministic_id(self):
        c1 = RootCauseCluster.build("T", "D", dominant_type=CorrelationType.SYSTEMIC_RISK)
        c2 = RootCauseCluster.build("T", "D", dominant_type=CorrelationType.SYSTEMIC_RISK)
        assert c1.cluster_id == c2.cluster_id


# ── InitiativeImpact ───────────────────────────────────────────────────────────

class TestInitiativeImpact:
    def test_frozen(self):
        imp = InitiativeImpact.build("security", "Desc", "transformative")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            imp.magnitude = "x"  # type: ignore[misc]

    def test_invalid_magnitude(self):
        with pytest.raises(ValueError):
            InitiativeImpact.build("security", "D", "enormous")

    def test_valid_magnitudes(self):
        for m in ("transformative", "significant", "moderate", "incremental"):
            imp = InitiativeImpact.build("security", "D", m)
            assert imp.magnitude == m


# ── EngineeringInitiative ──────────────────────────────────────────────────────

class TestEngineeringInitiative:
    def test_frozen(self):
        ini = EngineeringInitiative.build("T", "D", InitiativePriority.HIGH)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ini.title = "x"  # type: ignore[misc]

    def test_is_high_priority(self):
        assert EngineeringInitiative.build("T", "D", InitiativePriority.CRITICAL).is_high_priority
        assert not EngineeringInitiative.build("T", "D", InitiativePriority.LOW).is_high_priority

    def test_impact_count(self):
        imp = InitiativeImpact.build("security", "D", "significant")
        ini = EngineeringInitiative.build("T", "D", InitiativePriority.HIGH, impacts=(imp,))
        assert ini.impact_count == 1

    def test_deterministic_id(self):
        i1 = EngineeringInitiative.build("T", "D", InitiativePriority.HIGH)
        i2 = EngineeringInitiative.build("T", "D", InitiativePriority.HIGH)
        assert i1.initiative_id == i2.initiative_id

    def test_version(self):
        ini = EngineeringInitiative.build("T", "D", InitiativePriority.MEDIUM)
        assert ini.correlation_version == CORRELATION_VERSION


# ── CorrelationMetrics ─────────────────────────────────────────────────────────

class TestCorrelationMetrics:
    def test_frozen(self):
        m = CorrelationMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.correlations_found = 5  # type: ignore[misc]

    def test_defaults_zero(self):
        m = CorrelationMetrics()
        assert m.correlations_found == 0
        assert m.correlation_time_ms == 0.0


# ── CorrelationResult ──────────────────────────────────────────────────────────

class TestCorrelationResult:
    def test_frozen(self):
        r = CorrelationResult(scan_id="s1")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            r.scan_id = "x"  # type: ignore[misc]

    def test_is_empty(self):
        assert CorrelationResult(scan_id="s1").is_empty

    def test_version(self):
        assert CorrelationResult(scan_id="s1").correlation_version == CORRELATION_VERSION

    def test_high_priority_initiatives(self):
        ini = EngineeringInitiative.build("T", "D", InitiativePriority.CRITICAL)
        r = CorrelationResult(scan_id="s1", initiatives=(ini,))
        assert len(r.high_priority_initiatives) == 1

    def test_summary(self):
        r = CorrelationResult(scan_id="s1")
        assert "s1" in r.summary()


# ── Strategies ─────────────────────────────────────────────────────────────────

class TestDefaultStrategies:
    def test_five_strategies(self):
        assert len(DEFAULT_STRATEGIES) >= 5

    def test_all_are_strategies(self):
        for s in DEFAULT_STRATEGIES:
            assert isinstance(s, CorrelationStrategy)

    def test_all_have_strategy_id(self):
        for s in DEFAULT_STRATEGIES:
            assert s.strategy_id != "strategy.base"


class TestBusFactorSecurityStrategy:
    def test_fires_with_weak_dna(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        ctx = _ctx()
        result = BusFactorSecurityStrategy().correlate(ctx, dna, decisions)
        assert len(result) == 1
        assert result[0].correlation_type == CorrelationType.SECURITY_CONCENTRATION

    def test_no_fire_strong_dna(self):
        dna = _strong_dna()
        ctx = _ctx()
        result = BusFactorSecurityStrategy().correlate(ctx, dna, ())
        assert result == []

    def test_no_fire_without_dna(self):
        ctx = _ctx()
        assert BusFactorSecurityStrategy().applies_to(ctx, None, ()) is False

    def test_correlation_has_signals(self):
        dna = _weak_dna()
        ctx = _ctx()
        result = BusFactorSecurityStrategy().correlate(ctx, dna, ())
        assert len(result[0].signals) >= 2


class TestTechnicalDebtClusterStrategy:
    def test_fires_with_two_gaps(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.1, "minimal"),
            security_maturity=MaturityScore(0.7, "strong"),
            documentation_maturity=MaturityScore(0.08, "minimal"),
            repository_health_score=8.0,
        )
        result = TechnicalDebtClusterStrategy().correlate(_ctx(), dna, ())
        assert len(result) == 1
        assert result[0].correlation_type == CorrelationType.TECHNICAL_DEBT_CLUSTER

    def test_no_fire_one_gap(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.1, "minimal"),
            security_maturity=MaturityScore(0.7, "strong"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=8.0,
        )
        result = TechnicalDebtClusterStrategy().correlate(_ctx(), dna, ())
        assert result == []


class TestArchitecturalRiskStrategy:
    def test_fires_with_obs_and_arch_decision(self):
        obs = [KnowledgeObservation.build("pattern", f"Pattern {i}", "D") for i in range(4)]
        ctx = _ctx(observations=obs)
        dna = _weak_dna()
        # Reason over the observation-rich context so PatternHotspotRule fires
        decisions = ReasoningEngine().reason(ctx, dna).decisions
        result = ArchitecturalRiskStrategy().correlate(ctx, dna, decisions)
        assert len(result) == 1
        assert result[0].correlation_type == CorrelationType.ARCHITECTURAL_BOTTLENECK

    def test_not_applies_without_obs_or_arch_decisions(self):
        ctx = _ctx()
        assert ArchitecturalRiskStrategy().applies_to(ctx, None, ()) is False


class TestComplianceRiskStrategy:
    def test_fires_all_low(self):
        dna = _weak_dna()
        result = ComplianceRiskStrategy().correlate(_ctx(), dna, ())
        assert len(result) == 1
        assert result[0].correlation_type == CorrelationType.COMPLIANCE_RISK

    def test_no_fire_security_ok(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.1, "minimal"),
            security_maturity=MaturityScore(0.7, "strong"),
            documentation_maturity=MaturityScore(0.1, "minimal"),
            repository_health_score=4.0,
        )
        result = ComplianceRiskStrategy().correlate(_ctx(), dna, ())
        assert result == []


class TestSystemicRiskStrategy:
    def test_fires_with_many_high_decisions(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = SystemicRiskStrategy().correlate(_ctx(), dna, decisions)
        assert len(result) >= 1

    def test_no_fire_few_decisions(self):
        result = SystemicRiskStrategy().correlate(_ctx(), None, ())
        assert result == []

    def test_not_applies_below_threshold(self):
        assert SystemicRiskStrategy().applies_to(_ctx(), None, ()) is False


# ── CorrelationEngine ──────────────────────────────────────────────────────────

class TestCorrelationEngine:
    def test_instantiable(self):
        assert CorrelationEngine() is not None

    def test_version_constant(self):
        assert CorrelationEngine.CORRELATION_VERSION == "correlation/1.0"

    def test_custom_strategies(self):
        eng = CorrelationEngine(strategies=[BusFactorSecurityStrategy()])
        assert len(eng.strategies) == 1

    def test_returns_result(self):
        result = CorrelationEngine().correlate(_ctx())
        assert isinstance(result, CorrelationResult)

    def test_scan_id_preserved(self):
        result = CorrelationEngine().correlate(_ctx())
        assert result.scan_id == "scan-test"

    def test_empty_no_correlations_strong_dna(self):
        result = CorrelationEngine().correlate(_ctx(), _strong_dna(), ())
        assert result.is_empty is True

    def test_weak_dna_produces_correlations(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        assert not result.is_empty

    def test_metrics_timing_set(self):
        result = CorrelationEngine().correlate(_ctx())
        assert result.metrics.correlation_time_ms >= 0.0

    def test_metrics_strategies_applied(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        assert result.metrics.strategies_applied >= 1

    def test_root_causes_produced(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        assert len(result.root_causes) >= 1

    def test_initiatives_produced(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        assert len(result.initiatives) >= 1

    def test_produced_at_set(self):
        result = CorrelationEngine().correlate(_ctx())
        assert result.produced_at is not None

    def test_strategy_error_isolation(self):
        class BadStrategy(CorrelationStrategy):
            strategy_id = "strategy.bad"
            strategy_version = "1.0"
            description = "always fails"
            def applies_to(self, ctx, dna, decisions): return True
            def correlate(self, ctx, dna, decisions): raise RuntimeError("test")
        result = CorrelationEngine(strategies=[BadStrategy()]).correlate(_ctx())
        assert result.is_empty is True

    def test_high_priority_initiatives(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        hp = result.high_priority_initiatives
        assert len(hp) >= 1

    def test_initiatives_have_impacts(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        for ini in result.initiatives:
            assert ini.impact_count >= 1


# ── Root Cause inference ───────────────────────────────────────────────────────

class TestRootCauseInference:
    def test_security_concentration_root_cause(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine(
            strategies=[BusFactorSecurityStrategy()]
        ).correlate(_ctx(), dna, decisions)
        assert any("Security" in rc.title for rc in result.root_causes)

    def test_debt_root_cause(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine(
            strategies=[TechnicalDebtClusterStrategy()]
        ).correlate(_ctx(), dna, decisions)
        assert any("Debt" in rc.title or "Deferred" in rc.title for rc in result.root_causes)

    def test_root_causes_have_evidence(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        for rc in result.root_causes:
            assert len(rc.evidence) >= 1


# ── Cluster formation ──────────────────────────────────────────────────────────

class TestClusterFormation:
    def test_clusters_formed_with_multiple_root_causes(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        assert len(result.clusters) >= 1

    def test_clusters_reference_root_causes(self):
        dna = _weak_dna()
        decisions = _decisions(dna)
        result = CorrelationEngine().correlate(_ctx(), dna, decisions)
        rc_ids = {rc.root_cause_id for rc in result.root_causes}
        for cluster in result.clusters:
            for rcid in cluster.root_cause_ids:
                assert rcid in rc_ids


# ── Cross-layer compatibility ──────────────────────────────────────────────────

class TestCompatibility:
    def test_ga6a_decisions_consumed_by_ga6b(self):
        dna = _weak_dna()
        ctx = _ctx()
        reasoning = ReasoningEngine().reason(ctx, dna)
        result = CorrelationEngine().correlate(ctx, dna, reasoning.decisions)
        assert result.metrics.decisions_consumed == len(reasoning.decisions)

    def test_ga5d_context_unchanged(self):
        from venruk.intelligence.knowledge import KnowledgeEngine, EngineeringKnowledgeContext
        eng = KnowledgeEngine()
        ctx = eng.build_context("s", eng.create_registry())
        assert isinstance(ctx, EngineeringKnowledgeContext)

    def test_no_filesystem_access(self):
        import inspect
        src = inspect.getsource(CorrelationEngine.correlate)
        assert "open(" not in src
        assert "os.walk" not in src

    def test_ga5b_ga5c_unchanged(self):
        from venruk.intelligence.repository.capabilities import (
            RepositoryPatternCapability, RepositoryDNACapability,
        )
        assert RepositoryPatternCapability.capability_id == "capability.repository_pattern"
        assert RepositoryDNACapability.capability_id == "capability.repository_dna"
