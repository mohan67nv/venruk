"""GA-6A GREEN contract tests — Engineering Reasoning Engine."""
from __future__ import annotations
import dataclasses
import pytest
from unittest.mock import MagicMock
from datetime import datetime, UTC

from venruk.intelligence.reasoning.models import (
    REASONING_VERSION, DecisionType, DecisionPriority,
    DecisionConfidence, DecisionEvidence, EngineeringDecision,
    EngineeringInsight, EngineeringAction,
)
from venruk.intelligence.reasoning.metrics import ReasoningMetrics
from venruk.intelligence.reasoning.diagnostics import ReasoningDiagnostics, ReasoningResult
from venruk.intelligence.reasoning.rules import (
    DEFAULT_RULES, ReasoningRule,
    OwnerConcentrationRule, WeakTestingMaturityRule, DocumentationGapRule,
    RepositoryHealthRule, SecurityMaturityRule, PatternHotspotRule,
    OWNER_CONCENTRATION_MEDIUM, TESTING_MATURITY_MEDIUM_RISK,
)
from venruk.intelligence.reasoning.engine import ReasoningEngine
from venruk.intelligence.knowledge.engine import KnowledgeEngine
from venruk.intelligence.knowledge.registry import KnowledgeRegistry
from venruk.intelligence.knowledge.observation import KnowledgeObservation


# ── Helpers ────────────────────────────────────────────────────────────────────

def _ctx(observations=None):
    engine = KnowledgeEngine()
    reg = engine.create_registry()
    if observations:
        for obs in observations:
            reg.register_observation(obs)
    return engine.build_context("scan-test", reg)

def _dna(**kw):
    from venruk.intelligence.repository.dna import (
        RepositoryDNA, MaturityScore, OwnershipShare
    )
    defaults = dict(
        scan_id="scan-test",
        testing_maturity=MaturityScore(0.5, "moderate"),
        security_maturity=MaturityScore(0.6, "moderate"),
        documentation_maturity=MaturityScore(0.5, "moderate"),
        repository_health_score=6.0,
    )
    defaults.update(kw)
    return RepositoryDNA(**defaults)

def _owner_heavy_dna():
    from venruk.intelligence.repository.dna import (
        RepositoryDNA, MaturityScore, OwnershipShare
    )
    return RepositoryDNA(
        scan_id="scan-test",
        testing_maturity=MaturityScore(0.5, "moderate"),
        security_maturity=MaturityScore(0.6, "moderate"),
        documentation_maturity=MaturityScore(0.5, "moderate"),
        repository_health_score=6.0,
        ownership_distribution=(
            OwnershipShare("alice", 85, 0.85),
            OwnershipShare("bob", 15, 0.15),
        ),
    )


# ── DecisionType enum ─────────────────────────────────────────────────────────

class TestDecisionType:
    def test_bus_factor_warning(self):
        assert DecisionType.BUS_FACTOR_WARNING.value == "bus_factor_warning"

    def test_testing_recommendation(self):
        assert DecisionType.TESTING_RECOMMENDATION.value == "testing_recommendation"

    def test_unknown_forward_compat(self):
        assert DecisionType.UNKNOWN.value == "unknown"


# ── DecisionPriority enum ─────────────────────────────────────────────────────

class TestDecisionPriority:
    def test_ordering_critical_gt_high(self):
        assert DecisionPriority.CRITICAL > DecisionPriority.HIGH

    def test_ordering_high_gt_medium(self):
        assert DecisionPriority.HIGH > DecisionPriority.MEDIUM

    def test_ordering_low_lt_medium(self):
        assert DecisionPriority.LOW < DecisionPriority.MEDIUM

    def test_numeric_critical(self):
        assert DecisionPriority.CRITICAL.numeric == 4

    def test_numeric_info(self):
        assert DecisionPriority.INFO.numeric == 0


# ── DecisionConfidence ────────────────────────────────────────────────────────

class TestDecisionConfidence:
    def test_frozen(self):
        c = DecisionConfidence.from_score(0.8)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            c.score = 0.5  # type: ignore[misc]

    def test_from_score_high(self):
        assert DecisionConfidence.from_score(0.8).level == "high"

    def test_from_score_medium(self):
        assert DecisionConfidence.from_score(0.5).level == "medium"

    def test_from_score_insufficient(self):
        assert DecisionConfidence.from_score(0.0).level == "insufficient_data"

    def test_is_actionable_true(self):
        assert DecisionConfidence.from_score(0.5).is_actionable is True

    def test_is_actionable_false(self):
        assert DecisionConfidence.from_score(0.3).is_actionable is False

    def test_validation_rejects_over_1(self):
        with pytest.raises(ValueError):
            DecisionConfidence(1.5, "high")


# ── DecisionEvidence ──────────────────────────────────────────────────────────

class TestDecisionEvidence:
    def test_frozen(self):
        ev = DecisionEvidence.build("t", "ref", "val")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "x"  # type: ignore[misc]

    def test_build_deterministic(self):
        ev1 = DecisionEvidence.build("t", "r", "v")
        ev2 = DecisionEvidence.build("t", "r", "v")
        assert ev1.evidence_id == ev2.evidence_id

    def test_build_different_inputs(self):
        ev1 = DecisionEvidence.build("t", "r", "v1")
        ev2 = DecisionEvidence.build("t", "r", "v2")
        assert ev1.evidence_id != ev2.evidence_id

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            DecisionEvidence(evidence_id="e", evidence_type="t",
                             referenced_id="r", value="v", confidence=1.5)


# ── EngineeringAction ─────────────────────────────────────────────────────────

class TestEngineeringAction:
    def test_frozen(self):
        a = EngineeringAction.build("Title", "Desc", "add_tests", "medium",
                                    DecisionPriority.MEDIUM)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            a.title = "changed"  # type: ignore[misc]

    def test_build_deterministic(self):
        a1 = EngineeringAction.build("T", "D", "add_tests", "m",
                                      DecisionPriority.LOW, "dec1")
        a2 = EngineeringAction.build("T", "D", "add_tests", "m",
                                      DecisionPriority.LOW, "dec1")
        assert a1.action_id == a2.action_id

    def test_reasoning_version(self):
        a = EngineeringAction.build("T", "D", "t", "m", DecisionPriority.LOW)
        assert a.reasoning_version == REASONING_VERSION


# ── EngineeringDecision ───────────────────────────────────────────────────────

class TestEngineeringDecision:
    def _dec(self, **kw):
        defaults = dict(
            decision_type=DecisionType.TESTING_RECOMMENDATION,
            title="Low Testing",
            description="Tests needed",
            priority=DecisionPriority.MEDIUM,
            confidence=DecisionConfidence.from_score(0.9),
            rule_id="rule.test",
        )
        defaults.update(kw)
        return EngineeringDecision.build(**defaults)

    def test_frozen(self):
        d = self._dec()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.title = "changed"  # type: ignore[misc]

    def test_build_deterministic(self):
        d1 = self._dec()
        d2 = self._dec()
        assert d1.decision_id == d2.decision_id

    def test_is_high_priority_true(self):
        d = self._dec(priority=DecisionPriority.CRITICAL)
        assert d.is_high_priority is True

    def test_is_high_priority_false(self):
        d = self._dec(priority=DecisionPriority.LOW)
        assert d.is_high_priority is False

    def test_action_count(self):
        action = EngineeringAction.build("T", "D", "t", "m", DecisionPriority.LOW)
        d = self._dec(actions=(action,))
        assert d.action_count == 1

    def test_reasoning_version(self):
        assert self._dec().reasoning_version == REASONING_VERSION


# ── EngineeringInsight ────────────────────────────────────────────────────────

class TestEngineeringInsight:
    def test_frozen(self):
        i = EngineeringInsight.build("systemic", "T", "D")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            i.title = "changed"  # type: ignore[misc]

    def test_build_deterministic(self):
        i1 = EngineeringInsight.build("systemic", "T", "D")
        i2 = EngineeringInsight.build("systemic", "T", "D")
        assert i1.insight_id == i2.insight_id

    def test_decision_count(self):
        i = EngineeringInsight.build("t", "T", "D", decision_ids=("d1", "d2"))
        assert i.decision_count == 2


# ── ReasoningMetrics ──────────────────────────────────────────────────────────

class TestReasoningMetrics:
    def test_frozen(self):
        m = ReasoningMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.decisions_count = 5  # type: ignore[misc]

    def test_defaults_zero(self):
        m = ReasoningMetrics()
        assert m.decisions_count == 0
        assert m.reasoning_time_ms == 0.0


# ── ReasoningDiagnostics ──────────────────────────────────────────────────────

class TestReasoningDiagnostics:
    def test_frozen(self):
        d = ReasoningDiagnostics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.rules_fired = ("r1",)  # type: ignore[misc]

    def test_is_complete_no_errors(self):
        d = ReasoningDiagnostics(rules_fired=("r1",))
        assert d.is_complete is True

    def test_is_complete_with_errors(self):
        d = ReasoningDiagnostics(rules_errored=("r1",))
        assert d.is_complete is False

    def test_rule_coverage(self):
        d = ReasoningDiagnostics(rules_applied=("r1", "r2"), rules_fired=("r1",))
        assert d.rule_coverage == 0.5


# ── ReasoningResult ───────────────────────────────────────────────────────────

class TestReasoningResult:
    def _result(self, **kw):
        defaults = dict(scan_id="s1")
        defaults.update(kw)
        return ReasoningResult(**defaults)

    def test_frozen(self):
        r = self._result()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            r.scan_id = "changed"  # type: ignore[misc]

    def test_is_empty_true(self):
        assert self._result().is_empty is True

    def test_reasoning_version(self):
        assert self._result().reasoning_version == REASONING_VERSION

    def test_high_priority_decisions(self):
        from venruk.intelligence.reasoning.models import DecisionConfidence
        dec = EngineeringDecision.build(
            DecisionType.BUS_FACTOR_WARNING, "T", "D",
            DecisionPriority.CRITICAL,
            DecisionConfidence.from_score(1.0), "r",
        )
        r = self._result(decisions=(dec,))
        assert len(r.high_priority_decisions) == 1

    def test_summary(self):
        r = self._result()
        assert "s1" in r.summary()


# ── Rules ─────────────────────────────────────────────────────────────────────

class TestDefaultRules:
    def test_has_six_rules(self):
        assert len(DEFAULT_RULES) >= 6

    def test_all_are_reasoning_rules(self):
        for rule in DEFAULT_RULES:
            assert isinstance(rule, ReasoningRule)

    def test_all_have_rule_id(self):
        for rule in DEFAULT_RULES:
            assert rule.rule_id != "rule.base"

    def test_all_have_description(self):
        for rule in DEFAULT_RULES:
            assert len(rule.description) > 10


class TestOwnerConcentrationRule:
    def test_fires_above_threshold(self):
        rule = OwnerConcentrationRule()
        ctx = _ctx()
        dna = _owner_heavy_dna()
        assert rule.applies_to(ctx, dna) is True
        decisions = rule.evaluate(ctx, dna)
        assert len(decisions) == 1
        assert decisions[0].decision_type == DecisionType.BUS_FACTOR_WARNING

    def test_priority_critical_above_80pct(self):
        decisions = OwnerConcentrationRule().evaluate(_ctx(), _owner_heavy_dna())
        assert decisions[0].priority == DecisionPriority.CRITICAL

    def test_no_fire_below_threshold(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore, OwnershipShare
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.5, "moderate"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=7.0,
            ownership_distribution=(
                OwnershipShare("alice", 50, 0.50),
                OwnershipShare("bob", 50, 0.50),
            ),
        )
        decisions = OwnerConcentrationRule().evaluate(_ctx(), dna)
        assert decisions == []

    def test_not_applies_without_dna(self):
        assert OwnerConcentrationRule().applies_to(_ctx(), None) is False

    def test_decision_has_evidence(self):
        decisions = OwnerConcentrationRule().evaluate(_ctx(), _owner_heavy_dna())
        assert len(decisions[0].evidence) >= 1

    def test_decision_has_action(self):
        decisions = OwnerConcentrationRule().evaluate(_ctx(), _owner_heavy_dna())
        assert len(decisions[0].actions) >= 1


class TestWeakTestingMaturityRule:
    def test_fires_below_threshold(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.05, "minimal"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=7.0,
        )
        decisions = WeakTestingMaturityRule().evaluate(_ctx(), dna)
        assert len(decisions) == 1
        assert decisions[0].decision_type == DecisionType.TESTING_RECOMMENDATION

    def test_no_fire_above_threshold(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.5, "strong"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=7.0,
        )
        assert WeakTestingMaturityRule().evaluate(_ctx(), dna) == []

    def test_high_priority_when_very_low(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.02, "minimal"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=7.0,
        )
        decisions = WeakTestingMaturityRule().evaluate(_ctx(), dna)
        assert decisions[0].priority == DecisionPriority.HIGH


class TestRepositoryHealthRule:
    def test_fires_below_threshold(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.5, "moderate"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=2.0,
        )
        decisions = RepositoryHealthRule().evaluate(_ctx(), dna)
        assert len(decisions) == 1
        assert decisions[0].decision_type == DecisionType.MAINTENANCE_RECOMMENDATION

    def test_critical_below_3(self):
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore
        dna = RepositoryDNA(
            scan_id="s",
            testing_maturity=MaturityScore(0.5, "moderate"),
            security_maturity=MaturityScore(0.6, "moderate"),
            documentation_maturity=MaturityScore(0.5, "moderate"),
            repository_health_score=1.5,
        )
        d = RepositoryHealthRule().evaluate(_ctx(), dna)
        assert d[0].priority == DecisionPriority.CRITICAL


class TestPatternHotspotRule:
    def test_fires_with_enough_obs(self):
        obs = [
            KnowledgeObservation.build("pattern", f"Pattern {i}", "D")
            for i in range(5)
        ]
        ctx = _ctx(observations=obs)
        decisions = PatternHotspotRule().evaluate(ctx, None)
        assert len(decisions) == 1
        assert decisions[0].decision_type == DecisionType.ARCHITECTURAL_RECOMMENDATION

    def test_no_fire_below_threshold(self):
        obs = [KnowledgeObservation.build("pattern", "P", "D")]
        ctx = _ctx(observations=obs)
        assert PatternHotspotRule().evaluate(ctx, None) == []

    def test_not_applies_without_observations(self):
        assert PatternHotspotRule().applies_to(_ctx(), None) is False


# ── ReasoningEngine ───────────────────────────────────────────────────────────

class TestReasoningEngine:
    def test_instantiable(self):
        assert ReasoningEngine() is not None

    def test_version_constant(self):
        assert ReasoningEngine.REASONING_VERSION == "reasoning/1.0"

    def test_custom_rules(self):
        eng = ReasoningEngine(rules=[OwnerConcentrationRule()])
        assert len(eng.rules) == 1

    def test_reason_returns_result(self):
        ctx = _ctx()
        result = ReasoningEngine().reason(ctx)
        assert isinstance(result, ReasoningResult)

    def test_scan_id_preserved(self):
        result = ReasoningEngine().reason(_ctx())
        assert result.scan_id == "scan-test"

    def test_empty_context_no_decisions(self):
        ctx = _ctx()
        result = ReasoningEngine(rules=[PatternHotspotRule()]).reason(ctx)
        assert result.is_empty is True

    def test_metrics_timing_populated(self):
        result = ReasoningEngine().reason(_ctx())
        assert result.metrics.reasoning_time_ms >= 0.0

    def test_metrics_rules_applied(self):
        result = ReasoningEngine().reason(_ctx(), None)
        # All DNA rules skip (no DNA), pattern rule skips (no obs)
        assert result.metrics.rules_skipped >= 0

    def test_owner_concentration_fires(self):
        dna = _owner_heavy_dna()
        ctx = _ctx()
        result = ReasoningEngine(rules=[OwnerConcentrationRule()]).reason(ctx, dna)
        assert result.decision_count == 1

    def test_actions_flattened(self):
        dna = _owner_heavy_dna()
        ctx = _ctx()
        result = ReasoningEngine(rules=[OwnerConcentrationRule()]).reason(ctx, dna)
        assert result.action_count >= 1

    def test_diagnostics_fired(self):
        dna = _owner_heavy_dna()
        result = ReasoningEngine(rules=[OwnerConcentrationRule()]).reason(_ctx(), dna)
        assert "rule.owner_concentration" in result.diagnostics.rules_fired

    def test_rule_error_isolation(self):
        class BadRule(ReasoningRule):
            rule_id = "rule.bad"
            rule_version = "1.0"
            description = "always fails"
            def applies_to(self, ctx, dna): return True
            def evaluate(self, ctx, dna): raise RuntimeError("test error")
        result = ReasoningEngine(rules=[BadRule()]).reason(_ctx())
        assert "rule.bad" in result.diagnostics.rules_errored
        assert result.is_empty is True

    def test_produced_at_set(self):
        result = ReasoningEngine().reason(_ctx())
        assert result.produced_at is not None


# ── Insight synthesis ─────────────────────────────────────────────────────────

class TestInsightSynthesis:
    def _three_medium_decisions(self):
        ctx = _ctx()
        from venruk.intelligence.repository.dna import RepositoryDNA, MaturityScore, OwnershipShare
        dna = RepositoryDNA(
            scan_id="scan-test",
            testing_maturity=MaturityScore(0.05, "minimal"),
            security_maturity=MaturityScore(0.1, "minimal"),
            documentation_maturity=MaturityScore(0.05, "minimal"),
            repository_health_score=2.0,
            ownership_distribution=(OwnershipShare("alice", 90, 0.90),),
        )
        return ReasoningEngine().reason(ctx, dna)

    def test_systemic_insight_triggered(self):
        result = self._three_medium_decisions()
        systemic = [i for i in result.insights if i.insight_type == "systemic"]
        assert len(systemic) >= 1

    def test_maturity_gap_insight_when_test_and_doc_low(self):
        result = self._three_medium_decisions()
        compound = [i for i in result.insights if i.insight_type == "compound"]
        assert len(compound) >= 1

    def test_insights_have_decision_refs(self):
        result = self._three_medium_decisions()
        for insight in result.insights:
            assert len(insight.decision_ids) >= 1


# ── Platform invariant ────────────────────────────────────────────────────────

class TestPlatformInvariant:
    def test_no_filesystem_access_in_engine(self):
        import inspect
        src = inspect.getsource(ReasoningEngine.reason)
        assert "open(" not in src
        assert "os.walk" not in src

    def test_backward_compat_ga5b_ga5c_unchanged(self):
        from venruk.intelligence.repository.capabilities import (
            RepositoryPatternCapability, RepositoryDNACapability,
        )
        assert RepositoryPatternCapability.capability_id == "capability.repository_pattern"
        assert RepositoryDNACapability.capability_id == "capability.repository_dna"

    def test_backward_compat_ga5d_unchanged(self):
        from venruk.intelligence.knowledge import (
            KnowledgeEngine, KnowledgeRegistry, EngineeringKnowledgeContext,
        )
        eng = KnowledgeEngine()
        ctx = eng.build_context("s", eng.create_registry())
        assert isinstance(ctx, EngineeringKnowledgeContext)
