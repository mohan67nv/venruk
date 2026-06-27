"""GA-7E GREEN — ExplainabilityEngine contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC

from venruk.intelligence.explainability.explainability_models import (
    ExplainabilityRecord, ConfidenceBreakdown, ContributingEngines, RootCauseTrace,
)
from venruk.intelligence.explainability.evidence_graph import (
    EvidenceGraph, EvidenceGraphNode, EvidenceGraphEdge,
)
from venruk.intelligence.explainability.explain import ExplanationEngine
from venruk.intelligence.explainability.trace import RootCauseTracer
from venruk.intelligence.explainability.confidence import ConfidenceAggregator
from venruk.intelligence.explainability.engine import ExplainabilityEngine


# ══════════════════════════════════════════════════════════════════════════
# Models
# ══════════════════════════════════════════════════════════════════════════

class TestConfidenceBreakdown:
    def test_frozen(self):
        b = ConfidenceBreakdown()
        with pytest.raises(AttributeError): b.final_confidence = 0.5

    def test_build_empty(self):
        b = ConfidenceBreakdown.build()
        assert b.final_confidence == 0.0
        assert b.dimensions == 0

    def test_build_single_source(self):
        b = ConfidenceBreakdown.build(reasoning_confidence=0.8)
        assert b.final_confidence == 0.8
        assert b.dimensions == 1

    def test_build_multi_source(self):
        b = ConfidenceBreakdown.build(reasoning_confidence=0.8, memory_confidence=0.6)
        assert b.final_confidence == 0.7
        assert b.dimensions == 2


class TestContributingEngines:
    def test_engine_count(self):
        e = ContributingEngines(reasoning_engine=True, memory_engine=True)
        assert e.engine_count == 2

    def test_contributing_names(self):
        e = ContributingEngines(reasoning_engine=True, capability_engine=True)
        names = e.contributing_names
        assert "reasoning" in names
        assert "capability" in names

    def test_empty(self):
        e = ContributingEngines()
        assert e.engine_count == 0
        assert e.contributing_names == ()


class TestExplainabilityRecord:
    def test_frozen(self):
        r = ExplainabilityRecord.build("obj1", "decision")
        with pytest.raises(AttributeError): r.explanation = "changed"

    def test_build_generates_record_id(self):
        r = ExplainabilityRecord.build("obj1", "decision")
        assert r.record_id.startswith("exp.")

    def test_is_high_confidence(self):
        r = ExplainabilityRecord.build("x", "capability", confidence=0.85)
        assert r.is_high_confidence

    def test_is_auditable_true(self):
        engines = ContributingEngines(reasoning_engine=True)
        r = ExplainabilityRecord.build("x", "decision", evidence=("ev1",), contributing_engines=engines)
        assert r.is_auditable

    def test_is_auditable_false_no_evidence(self):
        r = ExplainabilityRecord.build("x", "decision")
        assert not r.is_auditable


class TestRootCauseTrace:
    def test_frozen(self):
        t = RootCauseTrace.build("obj1", "decision")
        with pytest.raises(AttributeError): t.explanation = "changed"

    def test_is_complete_true(self):
        t = RootCauseTrace.build("x", "decision", chain=("a", "b"))
        assert t.is_complete

    def test_is_complete_false_empty(self):
        t = RootCauseTrace.build("x", "decision")
        assert not t.is_complete


# ══════════════════════════════════════════════════════════════════════════
# Evidence Graph
# ══════════════════════════════════════════════════════════════════════════

class TestEvidenceGraphNode:
    def test_frozen(self):
        n = EvidenceGraphNode("d1", "decision", "Auth consolidation")
        with pytest.raises(AttributeError): n.label = "changed"


class TestEvidenceGraph:
    def test_add_node(self):
        g = EvidenceGraph()
        g.add_node(EvidenceGraphNode("d1", "decision"))
        assert g.node_count == 1

    def test_add_edge(self):
        g = EvidenceGraph()
        g.add_node(EvidenceGraphNode("d1", "decision"))
        g.add_edge("d1", "d2", "derived_from")
        assert len(g._edges) == 1

    def test_snapshot(self):
        g = EvidenceGraph()
        g.add_node(EvidenceGraphNode("d1", "decision"))
        snap = g.snapshot()
        assert snap.node_count == 1

    def test_snapshot_immutable(self):
        g = EvidenceGraph()
        g.add_node(EvidenceGraphNode("d1", "decision"))
        snap = g.snapshot()
        g.add_node(EvidenceGraphNode("d2", "finding"))
        assert snap.node_count == 1

    def test_traverse(self):
        g = EvidenceGraph()
        g.add_node(EvidenceGraphNode("d1", "decision"))
        g.add_node(EvidenceGraphNode("f1", "finding"))
        g.add_edge("d1", "f1", "derived_from")
        snap = g.snapshot()
        path = snap.traverse("d1")
        assert "d1" in path
        assert "f1" in path


# ══════════════════════════════════════════════════════════════════════════
# Explanation Engine
# ══════════════════════════════════════════════════════════════════════════

class TestExplanationEngine:
    def test_explain_decision(self):
        engine = ExplanationEngine()
        class FakeDecision:
            decision_id = "d1"
            confidence = 0.85
            title = "Consolidate auth"
            decision_type = type("Dt",(),{"value":"consolidation"})()
            rule_id = "rule_owner_concentration"
            description = "Multiple owners"
            reasoning_version = "reasoning/1.0"
        rec = engine.explain_decision(FakeDecision(), evidence=("ev1",))
        assert rec.object_type == "decision"
        assert rec.explanation != ""

    def test_explain_recommendation(self):
        engine = ExplanationEngine()
        class FakeRec:
            recommendation_id = "r1"
            confidence = 0.9
            title = "Reuse AuthService"
            recommendation_type = type("Rt",(),{"value":"reuse"})()
            reasoning = "Exists in 18 modules"
            affected_entity_ids = ("e1",)
            recommendation_version = "rec/1.0"
        rec = engine.explain_recommendation(FakeRec(), evidence=("ev1",))
        assert rec.object_type == "recommendation"

    def test_explain_capability(self):
        engine = ExplanationEngine()
        class FakeCap:
            capability_id = "c1"
            confidence = 0.92
            description = "AuthService"
            class Identity:
                canonical_name = "AuthService"
                category = "authentication"
            identity = Identity()
            scan_count = 3
            consumers = ("mod1", "mod2")
            providers = ("e1",)
            status = "active"
            memory_version = "memory/1.0"
            knowledge_version = "knowledge/1.0"
            produced_by = "capability_engine"
        rec = engine.explain_capability(FakeCap(), evidence=("tag: jwt",))
        assert rec.object_type == "capability"
        assert rec.explanation != ""

    def test_explain_entity(self):
        engine = ExplanationEngine()
        class FakeNode:
            node_id = "lid.123"
            entity_name = "AuthService"
            entity_type = "module"
            scan_count = 2
            confidence = 1.0
            graph_version = "graph/1.0"
            knowledge_version = "k/1.0"
            engine_version = "mem/1.0"
        rec = engine.explain_entity(FakeNode(), related_decisions=3)
        assert rec.explanation != ""


# ══════════════════════════════════════════════════════════════════════════
# RootCauseTracer
# ══════════════════════════════════════════════════════════════════════════

class TestRootCauseTracer:
    def test_why_no_result(self):
        tracer = RootCauseTracer()
        t = tracer.why("decision", "d1")
        assert not t.is_complete

    def test_trace_alias(self):
        tracer = RootCauseTracer()
        assert tracer.trace("decision", "d1") is not None


# ══════════════════════════════════════════════════════════════════════════
# ConfidenceAggregator
# ══════════════════════════════════════════════════════════════════════════

class TestConfidenceAggregator:
    def test_aggregate_single(self):
        agg = ConfidenceAggregator()
        b = agg.aggregate(reasoning_confidence=0.8)
        assert b.final_confidence > 0.5

    def test_aggregate_multiple(self):
        agg = ConfidenceAggregator()
        b = agg.aggregate(reasoning_confidence=0.9, memory_confidence=0.7, dna_confidence=0.6)
        assert 0.6 <= b.final_confidence <= 1.0
        assert b.dimensions == 3

    def test_aggregate_all_zero(self):
        agg = ConfidenceAggregator()
        b = agg.aggregate()
        assert b.final_confidence == 0.0


# ══════════════════════════════════════════════════════════════════════════
# ExplainabilityEngine
# ══════════════════════════════════════════════════════════════════════════

class TestExplainabilityEngine:
    def test_explain_no_result(self):
        engine = ExplainabilityEngine()
        exp = engine.explain("decision", "d1")
        assert exp.object_id == "d1"
        assert "No platform result" in exp.explanation

    def test_why_no_result(self):
        engine = ExplainabilityEngine()
        t = engine.why("decision", "d1")
        assert not t.is_complete

    def test_confidence_breakdown_method(self):
        engine = ExplainabilityEngine()
        b = engine.confidence_breakdown(reasoning=0.8, memory=0.7)
        assert b.dimensions >= 1

    def test_evidence_method(self):
        engine = ExplainabilityEngine()
        ev = engine.evidence("decision", "d1")
        assert "object_id" in ev

    def test_confidence_method(self):
        engine = ExplainabilityEngine()
        c = engine.confidence("decision", "d1")
        assert c == 0.0
