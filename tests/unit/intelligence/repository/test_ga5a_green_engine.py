"""GA-5A GREEN tests — RepositoryIntelligenceEngine + RepositoryKnowledge."""
from __future__ import annotations
import pytest
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.engine import RepositoryIntelligenceEngine
from venruk.intelligence.repository.knowledge import RepositoryKnowledge
from venruk.intelligence.repository.models import (
    CapabilityStatus, ObservationKind,
    RepositoryIntelligenceResult, RepositoryObservation,
    RepositoryPattern, RepositoryRecommendation,
)
from venruk.intelligence.repository.registry import CapabilityRegistry


# ── Helpers ──────────────────────────────────────────────────────────────────

class _FakeRiskSummary:
    total_findings = 5
    reachable_findings = 2
    mean_risk_score = 6.2
    analysis_complete = True


class _FakeScanSummary:
    pass


class _FakeEngine:
    def find_findings(self):
        return []

    def reachable_findings(self):
        return []

    def risk_summary(self):
        return _FakeRiskSummary()

    def highest_risk(self, n=10):
        return []

    def owners(self):
        return ["alice", "bob"]

    def summary(self):
        return _FakeScanSummary()


class _FakeContext:
    scan_id = "scan-abc"
    findings = [object(), object(), object()]
    has_attack_paths = True
    analysis_complete = True
    grade = "B"
    store_backend = "filesystem"


def _make_knowledge(has_findings=True, has_attack_paths=True):
    ctx = _FakeContext()
    ctx.findings = [object()] if has_findings else []
    ctx.has_attack_paths = has_attack_paths
    return RepositoryKnowledge(context=ctx, engine=_FakeEngine())


def _obs(oid="obs-1"):
    return RepositoryObservation(
        observation_id=oid, capability_id="cap.stub",
        kind=ObservationKind.SECURITY, title="Test", description="desc",
    )


def _pat(pid="pat-1"):
    return RepositoryPattern(
        pattern_id=pid, capability_id="cap.stub",
        kind=ObservationKind.SECURITY, name="SQLi", description="desc",
        occurrence_count=4,
    )


def _rec(rid="rec-1"):
    return RepositoryRecommendation(
        recommendation_id=rid, capability_id="cap.stub",
        title="Fix it", description="desc", priority=2,
    )


# ── Stub capabilities ─────────────────────────────────────────────────────────

class _ObsCapability(RepositoryCapability):
    capability_id = "capability.obs"

    def run(self, knowledge):
        return [_obs()]


class _PatCapability(RepositoryCapability):
    capability_id = "capability.pat"

    def run(self, knowledge):
        return [_pat()]


class _RecCapability(RepositoryCapability):
    capability_id = "capability.rec"

    def run(self, knowledge):
        return [_rec()]


class _ErrorCapability(RepositoryCapability):
    capability_id = "capability.error"

    def run(self, knowledge):
        raise RuntimeError("Simulated capability failure")


class _SkipCapability(RepositoryCapability):
    capability_id = "capability.skip"
    requires_attack_paths = True  # will be skipped when no attack paths

    def run(self, knowledge):
        return []


# ── RepositoryKnowledge tests ─────────────────────────────────────────────────

class TestRepositoryKnowledge:
    def test_scan_id(self):
        k = _make_knowledge()
        assert k.scan_id == "scan-abc"

    def test_has_findings_true(self):
        k = _make_knowledge(has_findings=True)
        assert k.has_findings is True

    def test_has_findings_false(self):
        k = _make_knowledge(has_findings=False)
        assert k.has_findings is False

    def test_has_attack_paths(self):
        k = _make_knowledge(has_attack_paths=True)
        assert k.has_attack_paths is True

    def test_grade(self):
        k = _make_knowledge()
        assert k.grade == "B"

    def test_store_backend(self):
        k = _make_knowledge()
        assert k.store_backend == "filesystem"

    def test_owners_delegated(self):
        k = _make_knowledge()
        assert k.owners() == ["alice", "bob"]

    def test_risk_summary_delegated(self):
        k = _make_knowledge()
        rs = k.risk_summary()
        assert rs.total_findings == 5

    def test_context_exposed(self):
        k = _make_knowledge()
        assert k.context is not None

    def test_engine_exposed(self):
        k = _make_knowledge()
        assert k.engine is not None


# ── RepositoryIntelligenceEngine tests ────────────────────────────────────────

class TestRepositoryIntelligenceEngine:
    def test_empty_registry_produces_empty_result(self):
        engine = RepositoryIntelligenceEngine()
        knowledge = _make_knowledge()
        result = engine.run(knowledge)
        assert isinstance(result, RepositoryIntelligenceResult)
        assert result.observations == ()
        assert result.patterns == ()
        assert result.recommendations == ()

    def test_engine_collects_observations(self):
        reg = CapabilityRegistry()
        reg.register(_ObsCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert len(result.observations) == 1
        assert result.observations[0].observation_id == "obs-1"

    def test_engine_collects_patterns(self):
        reg = CapabilityRegistry()
        reg.register(_PatCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert len(result.patterns) == 1

    def test_engine_collects_recommendations(self):
        reg = CapabilityRegistry()
        reg.register(_RecCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert len(result.recommendations) == 1

    def test_engine_multiple_capabilities(self):
        reg = CapabilityRegistry()
        reg.register(_ObsCapability())
        reg.register(_PatCapability())
        reg.register(_RecCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert len(result.observations) == 1
        assert len(result.patterns) == 1
        assert len(result.recommendations) == 1

    def test_error_capability_is_isolated(self):
        reg = CapabilityRegistry()
        reg.register(_ErrorCapability())
        reg.register(_ObsCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        # Still returns observations from the healthy capability
        assert len(result.observations) == 1
        # Error capability is recorded in diagnostics
        failed = [d for d in result.diagnostics if d.status == CapabilityStatus.FAILED]
        assert len(failed) == 1
        assert failed[0].error_message is not None

    def test_skip_capability_recorded(self):
        reg = CapabilityRegistry()
        reg.register(_SkipCapability())
        # No attack paths
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge(has_attack_paths=False))
        skipped = [d for d in result.diagnostics if d.status == CapabilityStatus.SKIPPED]
        assert len(skipped) == 1

    def test_diagnostics_count_matches_capabilities(self):
        reg = CapabilityRegistry()
        reg.register(_ObsCapability())
        reg.register(_PatCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert len(result.diagnostics) == 2

    def test_metrics_populated(self):
        reg = CapabilityRegistry()
        reg.register(_ObsCapability())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_make_knowledge())
        assert result.metrics.capabilities_run == 1
        assert result.metrics.capabilities_succeeded == 1
        assert result.metrics.total_observations == 1
        assert result.metrics.total_duration_ms >= 0.0

    def test_result_has_scan_id(self):
        engine = RepositoryIntelligenceEngine()
        result = engine.run(_make_knowledge())
        assert result.scan_id == "scan-abc"

    def test_result_has_produced_at(self):
        engine = RepositoryIntelligenceEngine()
        result = engine.run(_make_knowledge())
        assert result.produced_at is not None

    def test_engine_version_in_result(self):
        engine = RepositoryIntelligenceEngine()
        result = engine.run(_make_knowledge())
        assert "repository-intelligence" in result.engine_version

    def test_register_shortcut(self):
        engine = RepositoryIntelligenceEngine()
        engine.register(_ObsCapability())
        assert len(engine.capabilities()) == 1

    def test_capabilities_list(self):
        reg = CapabilityRegistry()
        reg.register(_ObsCapability())
        reg.register(_PatCapability())
        engine = RepositoryIntelligenceEngine(reg)
        caps = engine.capabilities()
        assert len(caps) == 2

    def test_insights_produced_with_findings(self):
        engine = RepositoryIntelligenceEngine()
        result = engine.run(_make_knowledge())
        # Engine synthesizes a risk posture insight when there are findings
        assert len(result.insights) >= 1

    def test_trust_params_accepted(self):
        engine = RepositoryIntelligenceEngine(
            identity_context={"user": "test"},
            audit_emitter=lambda x: None,
        )
        result = engine.run(_make_knowledge())
        assert isinstance(result, RepositoryIntelligenceResult)
