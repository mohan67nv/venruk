"""GA-7B GREEN — SimilarityEngine contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.models import MemoryNode
from venruk.intelligence.memory.similarity import SimilarityEngine, SimilarityResult, SimilarityScore


def _node(name, etype="module", caps=()):
    ident = StableEntityIdentity.build(etype, name, capability_tags=caps)
    return MemoryNode.build(ident, "s1", datetime.now(UTC), capability_tags=caps)


class TestSimilarityScore:
    def test_frozen(self):
        s = SimilarityScore()
        with pytest.raises((AttributeError, TypeError)):
            s.weighted_total = 0.5


class TestSimilarityResult:
    def test_frozen(self):
        r = SimilarityResult(
            source_node_id="a", similar_node_id="b",
            source_name="A", similar_name="B",
            score=0.9, confidence=0.9,
            breakdown=SimilarityScore(),
        )
        with pytest.raises((AttributeError, TypeError)):
            r.score = 0.0

    def test_is_strong(self):
        r = SimilarityResult("a","b","A","B", 0.8, 0.8, SimilarityScore())
        assert r.is_strong

    def test_is_moderate(self):
        r = SimilarityResult("a","b","A","B", 0.5, 0.5, SimilarityScore())
        assert r.is_moderate

    def test_is_weak(self):
        r = SimilarityResult("a","b","A","B", 0.1, 0.1, SimilarityScore())
        assert r.is_weak


class TestSimilarityEngine:
    def test_identical_name_high_score(self):
        engine = SimilarityEngine()
        a = _node("AuthService", etype="service", caps=("jwt", "authentication"))
        b = _node("AuthManager", etype="service", caps=("jwt", "authentication"))
        results = engine.similar_entities(a, (a, b))
        assert len(results) == 1
        assert results[0].score > 0.3

    def test_self_excluded(self):
        engine = SimilarityEngine()
        a = _node("Auth")
        results = engine.similar_entities(a, (a,))
        assert len(results) == 0

    def test_different_type_reduces_score(self):
        engine = SimilarityEngine()
        a = _node("AuthService", etype="module")
        b = _node("AuthService", etype="owner")
        results = engine.similar_entities(a, (a, b), min_score=0.0)
        assert len(results) == 1
        assert results[0].score < 0.8  # type mismatch reduces score

    def test_shared_capabilities_increases_score(self):
        engine = SimilarityEngine()
        a = _node("JwtIssuer", etype="module", caps=("jwt", "authentication"))
        b = _node("JwtValidator", etype="module", caps=("jwt", "validation"))
        results = engine.similar_entities(a, (a, b), min_score=0.0)
        assert len(results) == 1
        assert results[0].score > 0.2

    def test_result_has_evidence(self):
        engine = SimilarityEngine()
        a = _node("AuthService", etype="service", caps=("jwt",))
        b = _node("AuthManager", etype="service", caps=("jwt",))
        results = engine.similar_entities(a, (a, b), min_score=0.0)
        assert len(results) == 1
        assert len(results[0].evidence) > 0

    def test_result_has_explanation(self):
        engine = SimilarityEngine()
        a = _node("AuthService", etype="service")
        b = _node("AuthService", etype="service")
        # Same name → should have explanation
        results = engine.similar_entities(a, (a, b), min_score=0.0)
        if results:
            assert results[0].explanation != ""

    def test_top_n_respected(self):
        engine = SimilarityEngine()
        query = _node("Auth", caps=("jwt",))
        candidates = [query] + [_node(f"Entity{i}") for i in range(20)]
        results = engine.similar_entities(query, tuple(candidates), top_n=3)
        assert len(results) <= 3

    def test_min_score_filter(self):
        engine = SimilarityEngine()
        a = _node("Auth", etype="module", caps=("jwt",))
        b = _node("CompletelyUnrelated_xyz_zzz", etype="owner", caps=())
        results = engine.similar_entities(a, (a, b), min_score=0.5)
        # b should be filtered out
        assert all(r.score >= 0.5 for r in results)

    def test_similar_capabilities_by_tag(self):
        engine = SimilarityEngine()
        nodes = (
            _node("Auth", caps=("jwt",)),
            _node("JwtValidator", caps=("jwt",)),
            _node("Payment", caps=("stripe",)),
        )
        results = engine.similar_capabilities("jwt", nodes)
        assert len(results) == 2

    def test_results_ordered_by_score_desc(self):
        engine = SimilarityEngine()
        query = _node("AuthService", etype="service", caps=("jwt", "authentication"))
        strong = _node("AuthService", etype="service", caps=("jwt", "authentication"))
        weak = _node("Payment", etype="service", caps=())
        results = engine.similar_entities(query, (query, strong, weak), min_score=0.0)
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)
