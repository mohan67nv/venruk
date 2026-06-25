"""GA-7.2D GREEN — Complete cross-engine consistency audit.

Validates that ALL migrated engines follow identical Platform Core contracts.
This is the final consistency certification for Platform Core v1.
"""
from __future__ import annotations

import pytest
from venruk.platform import (
    PlatformResult, PlatformMetrics, PlatformVersion,
    PlatformProvenance, PlatformConfidence, PlatformTimer,
)

# All migrated engines
from venruk.intelligence.impact.migration import ImpactAnalysisV2
from venruk.intelligence.knowledge.migration import KnowledgeContextV2, KnowledgeMetricsV2
from venruk.intelligence.reasoning.migration import (
    EngineeringDecisionV2, EngineeringInsightV2, DecisionEvidenceV2,
)
from venruk.intelligence.correlation.migration import (
    CorrelationV2, RootCauseV2, EngineeringInitiativeV2,
    EvolutionSnapshotV2, EvolutionMetricsV2,
)
from venruk.intelligence.capabilities.migration import (
    RepositoryCapabilityV2, CapabilityIdentityV2,
    ExplainabilityRecordV2, MemorySummaryV2,
)
from venruk.intelligence.reasoning.models import DecisionType, DecisionPriority
from venruk.intelligence.correlation.models import CorrelationType


# ══════════════════════════════════════════════════════════════════════════════
# Universal PlatformResult test — runs against ALL result classes
# ══════════════════════════════════════════════════════════════════════════════

ALL_RESULTS = [
    lambda: ImpactAnalysisV2.build("x"),
    lambda: KnowledgeContextV2.build(scan_id="s1"),
    lambda: EngineeringDecisionV2.build(
        DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
    ),
    lambda: EngineeringInsightV2.build("arch", "T", "D"),
    lambda: DecisionEvidenceV2.build("finding", "f1", "v1"),
    lambda: CorrelationV2.build(
        CorrelationType.ARCHITECTURAL_BOTTLENECK, "T", "D",
    ),
    lambda: RootCauseV2.build("T", "D"),
    lambda: EngineeringInitiativeV2.build("T", "D", "high"),
    lambda: EvolutionSnapshotV2.build("scan-1"),
    lambda: RepositoryCapabilityV2.build("AuthService", category="security"),
    lambda: ExplainabilityRecordV2.build("obj-1", "finding", "Test"),
    lambda: MemorySummaryV2.build("repo-1", entities=10, edges=5, scans=2),
]

ALL_METRICS = [
    lambda: KnowledgeMetricsV2(entity_count=42, total_time_ms=100.0),
    lambda: EvolutionMetricsV2(snapshots_analyzed=5),
]


class TestCrossEngineConsistency:
    """Every migrated engine output must be a PlatformResult subclass."""

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_inherit_platform_result(self, factory):
        obj = factory()
        assert isinstance(obj, PlatformResult), \
            f"{type(obj).__name__} does NOT inherit PlatformResult"

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_have_platform_version(self, factory):
        obj = factory()
        assert isinstance(obj.version, PlatformVersion), \
            f"{type(obj).__name__} version is not PlatformVersion"

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_have_platform_provenance(self, factory):
        obj = factory()
        assert isinstance(obj.provenance, PlatformProvenance), \
            f"{type(obj).__name__} provenance is not PlatformProvenance"

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_have_platform_confidence(self, factory):
        obj = factory()
        assert isinstance(obj.confidence, PlatformConfidence), \
            f"{type(obj).__name__} confidence is not PlatformConfidence"

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_have_diagnostics(self, factory):
        obj = factory()
        assert hasattr(obj, "diagnostics"), \
            f"{type(obj).__name__} missing diagnostics"

    @pytest.mark.parametrize("factory", ALL_RESULTS)
    def test_all_have_identity(self, factory):
        obj = factory()
        assert obj.identity != "", \
            f"{type(obj).__name__} has empty identity"

    @pytest.mark.parametrize("factory", ALL_METRICS)
    def test_all_metrics_inherit_platform_metrics(self, factory):
        obj = factory()
        assert isinstance(obj, PlatformMetrics), \
            f"{type(obj).__name__} does NOT inherit PlatformMetrics"


# ══════════════════════════════════════════════════════════════════════════════
# ID Determinism — all SHA-256, no abs(hash(...))
# ══════════════════════════════════════════════════════════════════════════════

class TestIdDeterminismAll:
    def test_correlation_id_stable(self):
        c1 = CorrelationV2.build(
            CorrelationType.ARCHITECTURAL_BOTTLENECK, "Test", "Desc",
        )
        c2 = CorrelationV2.build(
            CorrelationType.ARCHITECTURAL_BOTTLENECK, "Test", "Desc",
        )
        assert c1.correlation_id == c2.correlation_id

    def test_root_cause_id_stable(self):
        r1 = RootCauseV2.build("Auth Architecture", "Desc", severity="high")
        r2 = RootCauseV2.build("Auth Architecture", "Desc", severity="high")
        assert r1.root_cause_id == r2.root_cause_id

    def test_initiative_id_stable(self):
        i1 = EngineeringInitiativeV2.build("Auth Modernization", "Desc", "high")
        i2 = EngineeringInitiativeV2.build("Auth Modernization", "Desc", "high")
        assert i1.initiative_id == i2.initiative_id

    def test_snapshot_id_stable(self):
        import datetime
        ts = datetime.datetime(2024, 1, 1, tzinfo=datetime.UTC)
        s1 = EvolutionSnapshotV2.build("scan-1", captured_at=ts)
        s2 = EvolutionSnapshotV2.build("scan-1", captured_at=ts)
        assert s1.snapshot_id == s2.snapshot_id


# ══════════════════════════════════════════════════════════════════════════════
# Cross-engine trust metadata consistency
# ══════════════════════════════════════════════════════════════════════════════

class TestTrustConsistency:
    def test_all_versions_are_non_empty(self):
        """No migrated engine should have empty version strings."""
        for factory in ALL_RESULTS:
            obj = factory()
            assert obj.version.engine_version != "", \
                f"{type(obj).__name__} has empty engine_version"
            assert obj.version.platform_api_version != "", \
                f"{type(obj).__name__} has empty platform_api_version"

    def test_all_provenance_names_match_engine(self):
        engines = {
            "ImpactAnalysisV2": "impact",
            "KnowledgeContextV2": "knowledge",
            "EngineeringDecisionV2": "reasoning",
            "CorrelationV2": "correlation",
            "RootCauseV2": "correlation",
            "EngineeringInitiativeV2": "correlation",
            "EvolutionSnapshotV2": "evolution",
            "RepositoryCapabilityV2": "capabilities",
            "ExplainabilityRecordV2": "explainability",
            "MemorySummaryV2": "memory-summary",
        }
        for factory in ALL_RESULTS:
            obj = factory()
            name = type(obj).__name__
            expected = engines.get(name)
            if expected and obj.provenance.engine_name != "platform-core":
                assert obj.provenance.engine_name == expected, \
                    f"{name}: expected provenance '{expected}', got '{obj.provenance.engine_name}'"

    def test_confidence_is_normalized(self):
        for factory in ALL_RESULTS:
            obj = factory()
            assert 0.0 <= obj.confidence.score <= 1.0, \
                f"{type(obj).__name__} confidence {obj.confidence.score} not in [0,1]"


# ══════════════════════════════════════════════════════════════════════════════
# Evolution-specific
# ══════════════════════════════════════════════════════════════════════════════

class TestEvolutionMigration:
    def test_snapshot_has_cross_layer_versions(self):
        s = EvolutionSnapshotV2.build("scan-1")
        assert s.knowledge_version == s.version.knowledge_version
        assert s.reasoning_version == s.version.reasoning_version
        assert s.correlation_version == s.version.correlation_version

    def test_evolution_metrics_has_all_platform_fields(self):
        m = EvolutionMetricsV2(
            snapshots_analyzed=10,
            total_time_ms=500.0,
            peak_memory_bytes=8192,
            cache_hits=100,
        )
        assert m.total_time_ms == 500.0
        assert m.peak_memory_bytes == 8192
        assert m.cache_hits == 100
        assert m.snapshots_analyzed == 10


# ══════════════════════════════════════════════════════════════════════════════
# Remaining engines — Capabilities, Explainability, Memory, Platform
# ══════════════════════════════════════════════════════════════════════════════

class TestCapabilitiesMigration:
    def test_capability_inherits_platform_result(self):
        cap = RepositoryCapabilityV2.build("Auth", category="security")
        assert isinstance(cap, PlatformResult)

    def test_capability_deterministic_id(self):
        c1 = RepositoryCapabilityV2.build("Auth")
        c2 = RepositoryCapabilityV2.build("Auth")
        assert c1.identity == c2.identity

    def test_capability_backward_alias(self):
        cap = RepositoryCapabilityV2.build("Auth")
        assert cap.capability_id == cap.identity


class TestExplainabilityMigration:
    def test_explain_inherits_platform_result(self):
        exp = ExplainabilityRecordV2.build("obj-1", "finding", "Test")
        assert isinstance(exp, PlatformResult)

    def test_explain_has_version(self):
        exp = ExplainabilityRecordV2.build("obj-1", "finding")
        assert isinstance(exp.version, PlatformVersion)
        assert exp.version.engine_version == "explainability/1.0"

    def test_explain_has_confidence(self):
        exp = ExplainabilityRecordV2.build("obj-1", "finding")
        assert isinstance(exp.confidence, PlatformConfidence)


class TestMemoryMigration:
    def test_memory_inherits_platform_result(self):
        mem = MemorySummaryV2.build("repo-1", entities=10, edges=5, scans=2)
        assert isinstance(mem, PlatformResult)
        assert mem.identity.startswith("mem.")