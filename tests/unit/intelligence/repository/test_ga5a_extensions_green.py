"""
GA-5A Extensions — GREEN contract tests (Platform Contract v2).

Covers:
  - RepositoryKnowledgeSnapshot contracts
  - RepositoryMetrics contracts (with performance fields)
  - RepositoryDiagnostics contracts
  - CapabilityResult contracts
  - RepositoryCapabilityRegistry alias
  - RepositoryIntelligenceResult v2 (knowledge_snapshot, capability_results)
  - Engine v2: populates new fields end-to-end
  - PerformanceBudget and ResourcePolicy
"""
from __future__ import annotations
import dataclasses
import pytest
from datetime import datetime, UTC

from venruk.intelligence.repository.models import (
    CapabilityDiagnostics, CapabilityResult, CapabilityStatus,
    InsightKind, ObservationKind,
    RepositoryDiagnostics, RepositoryKnowledgeSnapshot,
    RepositoryIntelligenceResult, RepositoryMetrics,
    RepositoryObservation, RepositoryPattern, RepositoryRecommendation,
)
from venruk.intelligence.repository.registry import (
    CapabilityRegistry, RepositoryCapabilityRegistry,
)
from venruk.intelligence.repository.performance import (
    BUDGET_CI, BUDGET_DEVELOPER, BUDGET_SERVER,
    DEFAULT_RESOURCE_POLICY, PerformanceBudget, ResourcePolicy,
)
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.engine import RepositoryIntelligenceEngine


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _obs(oid="obs-1", kind=ObservationKind.SECURITY):
    return RepositoryObservation(
        observation_id=oid, capability_id="cap.stub",
        kind=kind, title="Test", description="desc",
    )

def _pat(pid="pat-1", count=3):
    return RepositoryPattern(
        pattern_id=pid, capability_id="cap.stub",
        kind=ObservationKind.SECURITY, name="SQLi", description="d",
        occurrence_count=count,
    )

def _rec(rid="rec-1", prio=2):
    return RepositoryRecommendation(
        recommendation_id=rid, capability_id="cap.stub",
        title="Fix", description="d", priority=prio,
    )

class _FakeRiskSummary:
    total_findings = 3
    reachable_findings = 1
    mean_risk_score = 5.0
    analysis_complete = True

class _FakeEngine:
    def find_findings(self): return []
    def reachable_findings(self): return []
    def risk_summary(self): return _FakeRiskSummary()
    def highest_risk(self, n=10): return []
    def owners(self): return []
    def summary(self): return None

class _FakeContext:
    scan_id = "scan-ext"
    findings = [object()]
    has_attack_paths = False
    analysis_complete = True
    grade = "B"
    store_backend = "filesystem"

def _knowledge():
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge
    return RepositoryKnowledge(context=_FakeContext(), engine=_FakeEngine())

class _StubCap(RepositoryCapability):
    capability_id = "capability.stub"
    def run(self, knowledge): return [_obs(), _pat(), _rec()]

class _ErrorCap(RepositoryCapability):
    capability_id = "capability.error"
    def run(self, knowledge): raise RuntimeError("boom")

class _SkipCap(RepositoryCapability):
    capability_id = "capability.skip"
    requires_attack_paths = True
    def run(self, knowledge): return []


# ── RepositoryKnowledgeSnapshot ───────────────────────────────────────────────

class TestRepositoryKnowledgeSnapshot:
    def test_frozen(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            snap.scan_id = "changed"

    def test_defaults(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.knowledge_version == "knowledge/1.0"
        assert snap.engine_version == "repository-intelligence/1.0"
        assert snap.store_version is None
        assert snap.graph_version is None
        assert snap.graph_hash is None
        assert snap.repository_commit is None
        assert snap.policy_version is None
        assert snap.prompt_version is None
        assert snap.embedding_version is None
        assert snap.model_version is None

    def test_is_reproducible_true(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1", engine_version="v1")
        assert snap.is_reproducible() is True

    def test_is_reproducible_false_empty_scan(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="", engine_version="v1")
        assert snap.is_reproducible() is False

    def test_compliance_fields_keys(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        cf = snap.compliance_fields()
        assert "scan_id" in cf
        assert "engine_version" in cf
        assert "knowledge_version" in cf
        assert "produced_at" in cf

    def test_full_provenance(self):
        snap = RepositoryKnowledgeSnapshot(
            scan_id="s1",
            repository_commit="abc123",
            graph_hash="def456",
            policy_version="policy/2.0",
        )
        assert snap.repository_commit == "abc123"
        assert snap.graph_hash == "def456"
        assert snap.policy_version == "policy/2.0"

    def test_importable_from_package(self):
        from venruk.intelligence.repository import RepositoryKnowledgeSnapshot  # noqa
        assert RepositoryKnowledgeSnapshot is not None


# ── RepositoryMetrics ─────────────────────────────────────────────────────────

class TestRepositoryMetrics:
    def test_frozen(self):
        m = RepositoryMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.total_observations = 5

    def test_all_defaults_zero(self):
        m = RepositoryMetrics()
        assert m.total_observations == 0
        assert m.peak_memory_bytes == 0
        assert m.index_hits == 0
        assert m.index_misses == 0
        assert m.disk_reads == 0
        assert m.disk_writes == 0
        assert m.serialization_calls == 0

    def test_success_rate_zero_caps(self):
        m = RepositoryMetrics(capabilities_run=0)
        assert m.success_rate == 1.0

    def test_success_rate_partial(self):
        m = RepositoryMetrics(capabilities_run=4, capabilities_succeeded=3)
        assert m.success_rate == pytest.approx(0.75)

    def test_output_density_zero_succeeded(self):
        m = RepositoryMetrics(capabilities_succeeded=0)
        assert m.output_density == 0.0

    def test_output_density_computed(self):
        m = RepositoryMetrics(
            capabilities_succeeded=2,
            total_observations=4,
            total_patterns=2,
        )
        assert m.output_density == pytest.approx(3.0)

    def test_legacy_alias(self):
        from venruk.intelligence.repository.models import RepositoryIntelligenceMetrics
        assert RepositoryIntelligenceMetrics is RepositoryMetrics


# ── RepositoryDiagnostics ─────────────────────────────────────────────────────

class TestRepositoryDiagnostics:
    def test_frozen(self):
        d = RepositoryDiagnostics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.analysis_complete = False

    def test_defaults_healthy(self):
        d = RepositoryDiagnostics()
        assert d.analysis_complete is True
        assert d.truncated is False
        assert d.is_healthy is True
        assert d.warnings == ()
        assert d.errors == ()

    def test_unhealthy_when_errors(self):
        d = RepositoryDiagnostics(errors=("something went wrong",))
        assert d.is_healthy is False

    def test_unhealthy_when_truncated(self):
        d = RepositoryDiagnostics(truncated=True)
        assert d.is_healthy is False

    def test_unhealthy_when_incomplete(self):
        d = RepositoryDiagnostics(analysis_complete=False)
        assert d.is_healthy is False

    def test_failed_capability_ids(self):
        d = RepositoryDiagnostics(capabilities_failed=("cap.a", "cap.b"))
        assert "cap.a" in d.capabilities_failed


# ── CapabilityResult ──────────────────────────────────────────────────────────

class TestCapabilityResult:
    def test_frozen(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            cr.capability_id = "changed"

    def test_defaults_empty(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS)
        assert cr.observations == ()
        assert cr.patterns == ()
        assert cr.recommendations == ()
        assert cr.total_outputs == 0

    def test_total_outputs_counted(self):
        cr = CapabilityResult(
            "cap.x", CapabilityStatus.SUCCESS,
            observations=(_obs(),),
            patterns=(_pat(),),
            recommendations=(_rec(),),
        )
        assert cr.total_outputs == 3

    def test_succeeded_true(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS)
        assert cr.succeeded is True

    def test_succeeded_false_failed(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.FAILED)
        assert cr.succeeded is False

    def test_diagnostics_attached(self):
        diag = CapabilityDiagnostics("cap.x", CapabilityStatus.SUCCESS, duration_ms=12.5)
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS, diagnostics=diag)
        assert cr.diagnostics.duration_ms == 12.5


# ── RepositoryCapabilityRegistry alias ───────────────────────────────────────

class TestRepositoryCapabilityRegistryAlias:
    def test_alias_is_same_class(self):
        assert RepositoryCapabilityRegistry is CapabilityRegistry

    def test_alias_instantiable(self):
        reg = RepositoryCapabilityRegistry()
        assert len(reg) == 0

    def test_alias_register_and_get(self):
        reg = RepositoryCapabilityRegistry()
        reg.register(_StubCap())
        assert reg.has("capability.stub")


# ── RepositoryIntelligenceResult v2 ──────────────────────────────────────────

class TestRepositoryIntelligenceResultV2:
    def test_knowledge_snapshot_default_none(self):
        r = RepositoryIntelligenceResult()
        assert r.knowledge_snapshot is None

    def test_knowledge_snapshot_set(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        r = RepositoryIntelligenceResult(knowledge_snapshot=snap)
        assert r.knowledge_snapshot is snap
        assert r.knowledge_snapshot.scan_id == "s1"

    def test_capability_results_default_empty(self):
        r = RepositoryIntelligenceResult()
        assert r.capability_results == ()

    def test_capability_results_populated(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS)
        r = RepositoryIntelligenceResult(capability_results=(cr,))
        assert len(r.capability_results) == 1

    def test_capability_result_for(self):
        cr = CapabilityResult("cap.x", CapabilityStatus.SUCCESS)
        r = RepositoryIntelligenceResult(capability_results=(cr,))
        found = r.capability_result_for("cap.x")
        assert found is cr

    def test_capability_result_for_missing_returns_none(self):
        r = RepositoryIntelligenceResult()
        assert r.capability_result_for("cap.nonexistent") is None

    def test_repository_diagnostics_default_healthy(self):
        r = RepositoryIntelligenceResult()
        assert r.repository_diagnostics.is_healthy is True

    def test_repository_metrics_default_zero(self):
        r = RepositoryIntelligenceResult()
        assert r.repository_metrics.total_observations == 0

    def test_metrics_property_alias(self):
        r = RepositoryIntelligenceResult()
        assert r.metrics is r.repository_metrics


# ── Engine v2 end-to-end ───────────────────────────────────────────────────────

class TestEngineV2EndToEnd:
    def test_engine_populates_knowledge_snapshot(self):
        reg = CapabilityRegistry()
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())
        assert result.knowledge_snapshot is not None
        assert result.knowledge_snapshot.scan_id == "scan-ext"
        assert result.knowledge_snapshot.engine_version == "repository-intelligence/1.0"
        assert result.knowledge_snapshot.produced_at is not None

    def test_engine_populates_capability_results(self):
        reg = CapabilityRegistry()
        reg.register(_StubCap())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())
        assert len(result.capability_results) == 1
        cr = result.capability_results[0]
        assert cr.capability_id == "capability.stub"
        assert cr.status == CapabilityStatus.SUCCESS
        assert cr.total_outputs == 3  # 1 obs + 1 pat + 1 rec

    def test_engine_capability_result_failed(self):
        reg = CapabilityRegistry()
        reg.register(_ErrorCap())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())
        cr = result.capability_result_for("capability.error")
        assert cr is not None
        assert cr.status == CapabilityStatus.FAILED
        assert cr.total_outputs == 0

    def test_engine_capability_result_skipped(self):
        reg = CapabilityRegistry()
        reg.register(_SkipCap())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())  # no attack paths in fake context
        cr = result.capability_result_for("capability.skip")
        assert cr is not None
        assert cr.status == CapabilityStatus.SKIPPED

    def test_engine_repository_diagnostics_populated(self):
        reg = CapabilityRegistry()
        reg.register(_ErrorCap())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())
        diag = result.repository_diagnostics
        assert "capability.error" in diag.capabilities_failed
        assert len(diag.errors) >= 1

    def test_engine_repository_metrics_populated(self):
        reg = CapabilityRegistry()
        reg.register(_StubCap())
        engine = RepositoryIntelligenceEngine(reg)
        result = engine.run(_knowledge())
        m = result.repository_metrics
        assert m.capabilities_run == 1
        assert m.capabilities_succeeded == 1
        assert m.total_observations == 1
        assert m.total_patterns == 1
        assert m.total_recommendations == 1
        assert m.total_duration_ms >= 0.0

    def test_engine_accepts_budget_kwarg(self):
        budget = PerformanceBudget(max_duration_ms=10_000.0)
        engine = RepositoryIntelligenceEngine(budget=budget)
        result = engine.run(_knowledge())
        assert isinstance(result, RepositoryIntelligenceResult)

    def test_engine_accepts_policy_kwarg(self):
        policy = ResourcePolicy()
        engine = RepositoryIntelligenceEngine(policy=policy)
        result = engine.run(_knowledge())
        assert isinstance(result, RepositoryIntelligenceResult)


# ── PerformanceBudget ──────────────────────────────────────────────────────────

class TestPerformanceBudget:
    def test_frozen(self):
        b = PerformanceBudget()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            b.max_duration_ms = 1.0

    def test_defaults(self):
        b = PerformanceBudget()
        assert b.max_duration_ms == 5_000.0
        assert b.max_memory_mb == 256.0
        assert b.max_disk_reads == 0
        assert b.max_disk_writes == 0

    def test_within_budget_true(self):
        b = PerformanceBudget(max_duration_ms=1_000.0)
        assert b.is_within_budget(duration_ms=500.0) is True

    def test_within_budget_false_over_time(self):
        b = PerformanceBudget(max_duration_ms=1_000.0)
        assert b.is_within_budget(duration_ms=1_500.0) is False

    def test_within_budget_false_over_obs(self):
        b = PerformanceBudget(max_observations=100)
        assert b.is_within_budget(duration_ms=100.0, observation_count=200) is False

    def test_pre_defined_budgets_exist(self):
        assert BUDGET_DEVELOPER.max_duration_ms == 5_000.0
        assert BUDGET_CI.max_duration_ms == 30_000.0
        assert BUDGET_SERVER.max_duration_ms == 60_000.0

    def test_ci_budget_larger_than_dev(self):
        assert BUDGET_CI.max_duration_ms > BUDGET_DEVELOPER.max_duration_ms
        assert BUDGET_CI.max_memory_mb >= BUDGET_DEVELOPER.max_memory_mb


# ── ResourcePolicy ────────────────────────────────────────────────────────────

class TestResourcePolicy:
    def test_frozen(self):
        p = ResourcePolicy()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            p.allow_disk_reads_during_run = True

    def test_default_policy_is_strict(self):
        p = DEFAULT_RESOURCE_POLICY
        assert p.allow_disk_reads_during_run is False
        assert p.allow_disk_writes_during_run is False
        assert p.allow_network_during_run is False
        assert p.allow_ast_traversal is False
        assert p.allow_graph_traversal is False
        assert p.allow_parallel_capability_execution is False

    def test_max_capabilities_default(self):
        assert DEFAULT_RESOURCE_POLICY.max_capabilities_per_run == 64
