"""GA-7B GREEN — KnowledgeReuseEngine contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.index import SemanticIndex
from venruk.intelligence.memory.models import MemoryNode
from venruk.intelligence.memory.reuse import KnowledgeReuseEngine, ReuseCandidate


def _node(name, etype="module", caps=(), tags=()):
    ident = StableEntityIdentity.build(etype, name, capability_tags=caps)
    return MemoryNode.build(ident, "s1", datetime.now(UTC),
                            capability_tags=caps, tags=tags)


def _index(*nodes):
    idx = SemanticIndex()
    for n in nodes:
        idx.add_node(n)
    return idx


class TestReuseCandidate:
    def test_frozen(self):
        c = ReuseCandidate(
            node_id="n", entity_name="Auth", entity_type="module",
            capability_tags=(), match_score=0.8, match_type="exact",
            evidence=(), confidence=0.9, recommendation="Reuse Auth.",
        )
        with pytest.raises((AttributeError, TypeError)):
            c.match_score = 0.0

    def test_is_high_confidence(self):
        c = ReuseCandidate("n","Auth","module",(),0.9,"exact",(),0.8,"Reuse.")
        assert c.is_high_confidence

    def test_is_persistent(self):
        c = ReuseCandidate("n","Auth","module",(),0.9,"exact",(),0.8,"Reuse.", scan_count=3)
        assert c.is_persistent

    def test_not_persistent_single_scan(self):
        c = ReuseCandidate("n","Auth","module",(),0.9,"exact",(),0.8,"Reuse.", scan_count=1)
        assert not c.is_persistent


class TestKnowledgeReuseEngine:
    def test_exact_match_by_capability_tag(self):
        engine = KnowledgeReuseEngine()
        auth_node = _node("AuthService", caps=("jwt", "authentication"))
        idx = _index(auth_node)
        results = engine.knowledge_reuse("jwt authentication", idx)
        assert len(results) > 0
        assert results[0].entity_name == "AuthService"

    def test_no_match_returns_empty(self):
        engine = KnowledgeReuseEngine()
        node = _node("PaymentService", caps=("stripe", "billing"))
        idx = _index(node)
        results = engine.knowledge_reuse("kubernetes deployment", idx)
        assert len(results) == 0

    def test_partial_name_match(self):
        engine = KnowledgeReuseEngine()
        node = _node("JwtAuthenticationService", caps=("jwt",))
        idx = _index(node)
        results = engine.knowledge_reuse("jwt", idx, min_score=0.05)
        assert len(results) > 0

    def test_top_n_respected(self):
        engine = KnowledgeReuseEngine()
        nodes = [_node(f"Auth{i}", caps=("jwt",)) for i in range(10)]
        idx = _index(*nodes)
        results = engine.knowledge_reuse("jwt", idx, top_n=3)
        assert len(results) <= 3

    def test_results_ordered_by_score_desc(self):
        engine = KnowledgeReuseEngine()
        nodes = [_node(f"Auth{i}", caps=("jwt",)) for i in range(5)]
        idx = _index(*nodes)
        results = engine.knowledge_reuse("jwt", idx)
        scores = [r.match_score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_recommendation_not_empty(self):
        engine = KnowledgeReuseEngine()
        node = _node("AuthService", caps=("jwt",))
        idx = _index(node)
        results = engine.knowledge_reuse("jwt", idx, min_score=0.05)
        if results:
            assert results[0].recommendation != ""

    def test_evidence_not_empty_on_match(self):
        engine = KnowledgeReuseEngine()
        node = _node("JwtService", caps=("jwt",))
        idx = _index(node)
        results = engine.knowledge_reuse("jwt service", idx, min_score=0.05)
        if results:
            assert len(results[0].evidence) > 0

    def test_min_score_filter(self):
        engine = KnowledgeReuseEngine()
        node = _node("VeryDifferentName_xyz", caps=("unrelated",))
        idx = _index(node)
        results = engine.knowledge_reuse("jwt authentication", idx, min_score=0.5)
        assert len(results) == 0

    def test_retry_logic_match(self):
        engine = KnowledgeReuseEngine()
        node = _node("RetryHandler", caps=("retry", "resilience"))
        idx = _index(node)
        results = engine.knowledge_reuse("retry logic", idx, min_score=0.1)
        assert len(results) > 0
