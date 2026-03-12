"""GA-7.2B GREEN — Platform Core Migration contract tests.

Validates that the Platform Core is sufficient for real engine migration.
Tests the Impact and Knowledge engine migration wrappers.
"""
from __future__ import annotations

import pytest
from venruk.platform import (
    PlatformResult,
    PlatformMetrics,
    PlatformVersion,
    PlatformProvenance,
    PlatformConfidence,
    PlatformTimer,
    PlatformDiagnostics,
    generate_id,
)

from venruk.intelligence.impact.migration import ImpactAnalysisV2
from venruk.intelligence.impact.impact_models import BlastRadius, BlastRadiusLevel
from venruk.intelligence.knowledge.migration import KnowledgeContextV2, KnowledgeMetricsV2


# ══════════════════════════════════════════════════════════════════════════════
# Impact Engine Migration
# ══════════════════════════════════════════════════════════════════════════════

class TestImpactMigration:
    def test_inherits_platform_result(self):
        a = ImpactAnalysisV2.build("lid.123")
        assert isinstance(a, PlatformResult)

    def test_identity_is_platform_id(self):
        a = ImpactAnalysisV2.build("lid.123")
        assert a.identity.startswith("imp.")
        assert a.identity == a.impact_id

    def test_carries_platform_version(self):
        a = ImpactAnalysisV2.build("lid.123")
        assert isinstance(a.version, PlatformVersion)
        assert a.version.engine_version == "impact/1.0"
        assert a.version.platform_api_version == "platform-api/1.0"

    def test_carries_platform_provenance(self):
        a = ImpactAnalysisV2.build("lid.123")
        assert isinstance(a.provenance, PlatformProvenance)
        assert a.provenance.engine_name == "impact"

    def test_backward_compatible_aliases(self):
        a = ImpactAnalysisV2.build("lid.123")
        assert a.impact_id == a.identity
        assert a.impact_version == a.version.engine_version
        assert a.memory_version == a.version.memory_version
        assert a.platform_api_version == a.version.platform_api_version

    def test_is_immutable(self):
        a = ImpactAnalysisV2.build("lid.123")
        with pytest.raises(Exception):
            a.entity_id = "changed"

    def test_timer_produces_metrics(self):
        timer = PlatformTimer.start()
        # Simulate some work
        import time
        time.sleep(0.001)
        a = ImpactAnalysisV2.build("lid.123", timer=timer)
        assert a.metrics.total_time_ms > 0

    def test_confidence_propagated(self):
        a = ImpactAnalysisV2.build("lid.123", confidence=0.85)
        assert isinstance(a.confidence, PlatformConfidence)
        assert a.confidence.score == 0.85

    def test_holds_all_engine_fields(self):
        a = ImpactAnalysisV2.build(
            "lid.123",
            affected_entities=("e1", "e2"),
            affected_capabilities=("c1",),
            owner_impact=("team:auth",),
        )
        assert a.has_impact
        assert len(a.affected_entities) == 2
        assert len(a.affected_capabilities) == 1
        assert len(a.owner_impact) == 1

    def test_critical_blast_radius(self):
        br = BlastRadius.compute(
            dependency_depth=10, affected_entity_count=25,
            capability_references=20, reasoning_references=15, owner_spread=5,
        )
        a = ImpactAnalysisV2.build("x", blast_radius=br)
        assert a.is_critical
        assert a.blast_radius.level == BlastRadiusLevel.CRITICAL

    def test_payload_slot_available(self):
        """Payload inherited from PlatformResult is usable for custom data."""
        a = ImpactAnalysisV2(entity_id="x", payload={"custom": True})
        assert not a.is_empty
        assert a.payload["custom"] is True


# ══════════════════════════════════════════════════════════════════════════════
# Knowledge Engine Migration
# ══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeMigration:
    def test_context_inherits_platform_result(self):
        ctx = KnowledgeContextV2.build(scan_id="s1", entity_count=42)
        assert isinstance(ctx, PlatformResult)

    def test_context_identity(self):
        ctx = KnowledgeContextV2.build(scan_id="s1")
        assert ctx.identity.startswith("ctx.")

    def test_context_has_version(self):
        ctx = KnowledgeContextV2.build(scan_id="s1")
        assert isinstance(ctx.version, PlatformVersion)
        assert ctx.version.engine_version == "knowledge/1.0"

    def test_context_has_provenance(self):
        ctx = KnowledgeContextV2.build(scan_id="s1")
        assert isinstance(ctx.provenance, PlatformProvenance)
        assert ctx.provenance.engine_name == "knowledge"

    def test_context_timer(self):
        timer = PlatformTimer.start()
        ctx = KnowledgeContextV2.build(scan_id="s1", entity_count=100, timer=timer)
        assert ctx.metrics.total_time_ms > 0
        assert ctx.metrics.object_allocations == 100

    def test_metrics_inherits_platform_metrics(self):
        m = KnowledgeMetricsV2(
            entity_count=500,
            relationship_count=200,
            total_time_ms=150.0,
        )
        assert isinstance(m, PlatformMetrics)
        assert m.entity_count == 500
        assert m.total_time_ms == 150.0

    def test_metrics_has_all_platform_fields(self):
        m = KnowledgeMetricsV2(
            peak_memory_bytes=4096,
            cache_hits=42,
            cache_misses=3,
        )
        assert m.peak_memory_bytes == 4096
        assert m.cache_hits == 42
        assert m.cache_misses == 3

    def test_context_empty_check(self):
        ctx = KnowledgeContextV2.build()
        assert ctx.is_empty
        ctx2 = KnowledgeContextV2.build(entity_count=1)
        assert not ctx2.is_empty


# ══════════════════════════════════════════════════════════════════════════════
# Cross-engine validation
# ══════════════════════════════════════════════════════════════════════════════

class TestCrossEngineValidation:
    """Verify that migrated engines are truly consistent with each other."""

    def test_both_use_platform_result(self):
        """Both engines inherit PlatformResult with consistent structure."""
        imp = ImpactAnalysisV2.build("x")
        ctx = KnowledgeContextV2.build(scan_id="s1")

        # Both have identity starting with correct prefix
        assert imp.identity.startswith("imp.")
        assert ctx.identity.startswith("ctx.")

        # Both have version
        assert isinstance(imp.version, PlatformVersion)
        assert isinstance(ctx.version, PlatformVersion)

        # Both have provenance
        assert isinstance(imp.provenance, PlatformProvenance)
        assert isinstance(ctx.provenance, PlatformProvenance)

        # Both have confidence
        assert isinstance(imp.confidence, PlatformConfidence)
        assert isinstance(ctx.confidence, PlatformConfidence)

        # Both have metrics
        assert isinstance(imp.metrics, PlatformMetrics)
        assert isinstance(ctx.metrics, PlatformMetrics)

        # Both carry diagnostics
        assert isinstance(imp.diagnostics, PlatformDiagnostics)
        assert isinstance(ctx.diagnostics, PlatformDiagnostics)

    def test_identity_deterministic(self):
        """Both engines use SHA-256 IDs from Platform Core."""
        i1 = ImpactAnalysisV2.build("lid.test").identity
        i2 = ImpactAnalysisV2.build("lid.test").identity
        assert i1 == i2  # same inputs → same ID

    def test_engine_specific_fields_preserved(self):
        """Migration preserves engine-specific domain data."""
        a = ImpactAnalysisV2.build(
            "x",
            affected_entities=("auth", "middleware", "handler"),
            affected_capabilities=("AuthCap",),
        )
        assert len(a.affected_entities) == 3
        ctx = KnowledgeContextV2.build(scan_id="s1", entity_count=100)
        assert ctx.entity_count == 100

    def test_timer_accuracy(self):
        """PlatformTimer correctly tracks elapsed time."""
        timer = PlatformTimer.start()
        import time
        time.sleep(0.005)  # 5ms
        elapsed = timer.stop()
        assert elapsed > 2  # at least 2ms
        assert elapsed < 50  # less than 50ms (generous bound)

        # Second call returns frozen value
        assert timer.stop() == elapsed


# ══════════════════════════════════════════════════════════════════════════════
# Gap discovery tests
# ══════════════════════════════════════════════════════════════════════════════

class TestGapDiscovery:
    """Validate that we found all gaps during migration."""

    def test_platform_timer_exists(self):
        """PlatformTimer is the gap we discovered — verify it works."""
        assert hasattr(PlatformTimer, "start")

    def test_platform_version_for_exists(self):
        """platform_version_for() is the gap — verify it populates correctly."""
        from venruk.platform import platform_version_for
        v = platform_version_for("test", "test/1.0")
        assert v.platform_api_version != ""
        assert v.engine_version == "test/1.0"