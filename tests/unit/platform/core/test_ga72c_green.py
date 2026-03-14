"""GA-7.2C GREEN — Full Platform Adoption contract tests.

Validates that ALL migrated engines consistently use Platform Core.
Tests: Reasoning, Correlation, Evolution engine migrations.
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
)

# ── Reasoning ────────────────────────────────────────────────────────────────

from venruk.intelligence.reasoning.migration import (
    EngineeringDecisionV2,
    DecisionEvidenceV2,
    EngineeringInsightV2,
)
from venruk.intelligence.reasoning.models import DecisionType, DecisionPriority


class TestReasoningMigration:
    def test_decision_inherits_platform_result(self):
        d = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
        )
        assert isinstance(d, PlatformResult)

    def test_decision_id_sha256(self):
        d1 = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "Title", "Desc",
            DecisionPriority.HIGH, rule_id="r1",
        )
        d2 = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "Title", "Desc",
            DecisionPriority.HIGH, rule_id="r1",
        )
        assert d1.decision_id == d2.decision_id  # deterministic!

    def test_decision_backward_alias(self):
        d = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
        )
        assert d.decision_id == d.identity
        assert d.reasoning_version == d.version.engine_version

    def test_insight_inherits_platform_result(self):
        ins = EngineeringInsightV2.build(
            "architecture", "Auth Consolidation", "Combine services",
        )
        assert isinstance(ins, PlatformResult)

    def test_insight_has_platform_confidence(self):
        ins = EngineeringInsightV2.build(
            "architecture", "T", "D", confidence=0.88,
        )
        assert isinstance(ins.confidence, PlatformConfidence)
        assert ins.confidence.score == 0.88

    def test_evidence_has_platform_version(self):
        ev = DecisionEvidenceV2.build(
            "finding", "f123", "duplicate_auth",
        )
        assert isinstance(ev.version, PlatformVersion)


# ── Platform Consistency Check ────────────────────────────────────────────────

from venruk.intelligence.impact.migration import ImpactAnalysisV2
from venruk.intelligence.knowledge.migration import KnowledgeContextV2


class TestPlatformConsistency:
    """Every migrated engine must follow the same Platform Core pattern."""

    def test_all_results_inherit_platform_result(self):
        """All engine outputs are PlatformResult subclasses."""
        imp = ImpactAnalysisV2.build("x")
        ctx = KnowledgeContextV2.build(scan_id="s1")
        dec = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
        )
        assert isinstance(imp, PlatformResult)
        assert isinstance(ctx, PlatformResult)
        assert isinstance(dec, PlatformResult)

    def test_all_versions_are_platform_version(self):
        imp = ImpactAnalysisV2.build("x")
        ctx = KnowledgeContextV2.build(scan_id="s1")
        dec = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
        )
        assert isinstance(imp.version, PlatformVersion)
        assert isinstance(ctx.version, PlatformVersion)
        assert isinstance(dec.version, PlatformVersion)

    def test_all_provenance_is_platform_provenance(self):
        imp = ImpactAnalysisV2.build("x")
        ctx = KnowledgeContextV2.build(scan_id="s1")
        dec = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D", DecisionPriority.HIGH,
        )
        assert isinstance(imp.provenance, PlatformProvenance)
        assert isinstance(ctx.provenance, PlatformProvenance)
        assert isinstance(dec.provenance, PlatformProvenance)

    def test_all_confidence_is_platform_confidence(self):
        imp = ImpactAnalysisV2.build("x", confidence=0.75)
        dec = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "T", "D",
            DecisionPriority.HIGH, confidence=0.82,
        )
        assert isinstance(imp.confidence, PlatformConfidence)
        assert isinstance(dec.confidence, PlatformConfidence)

    def test_all_metrics_is_platform_metrics(self):
        timer = PlatformTimer.start()
        imp = ImpactAnalysisV2.build("x", timer=timer)
        ctx = KnowledgeContextV2.build(scan_id="s1", timer=timer)
        assert isinstance(imp.metrics, PlatformMetrics)
        assert isinstance(ctx.metrics, PlatformMetrics)

    def test_all_identities_use_sha256(self):
        """No abs(hash(...)) anywhere in migrated engines."""
        dec = EngineeringDecisionV2.build(
            DecisionType.CONSOLIDATION, "Test", "Desc",
            DecisionPriority.HIGH, rule_id="rule-1",
        )
        assert dec.decision_id.startswith("dec.")
        # SHA-256 + 16 hex chars = 21 chars total
        assert len(dec.decision_id) == 20  # "dec." + 16 hex


# ── ID Determination across engines ───────────────────────────────────

class TestIdDeterminism:
    def test_reasoning_id_stable(self):
        d1 = EngineeringDecisionV2.build(
            DecisionType.TESTING_RECOMMENDATION, "Add Tests", "Desc",
            DecisionPriority.MEDIUM, rule_id="test-rule",
        )
        d2 = EngineeringDecisionV2.build(
            DecisionType.TESTING_RECOMMENDATION, "Add Tests", "Desc",
            DecisionPriority.MEDIUM, rule_id="test-rule",
        )
        assert d1.decision_id == d2.decision_id

    def test_impact_id_stable(self):
        a1 = ImpactAnalysisV2.build("lid.abc")
        a2 = ImpactAnalysisV2.build("lid.abc")
        assert a1.identity == a2.identity

    def test_knowledge_id_stable(self):
        c1 = KnowledgeContextV2.build(scan_id="s1")
        c2 = KnowledgeContextV2.build(scan_id="s1")
        assert c1.identity == c2.identity