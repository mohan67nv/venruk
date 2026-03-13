"""GA-7C GREEN — RepositoryCapabilityEngine."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.capabilities.engine import (
    RepositoryCapabilityEngine, CapabilityIntelligenceResult,
    CapabilityEngineMetrics, CapabilityDiagnostics,
)
from venruk.intelligence.capabilities.capability_models import RepositoryCapability
from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.memory.identity import StableEntityIdentity


def _populated_memory():
    mem = RepositoryMemory("repo-1", store=InMemoryStore())
    for i in range(5):
        ident = StableEntityIdentity.build("module", f"Service{i}", capability_tags=(f"tag{i}", f"service"))
        mem._graph.add_node(ident, "s1", datetime.now(UTC), capability_tags=(f"tag{i}", "service"))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    mem._graph.register_scan("s1")
    # Add a second scan to create persistent entities
    for i in range(3):
        ident = StableEntityIdentity.build("module", f"Service{i}", capability_tags=(f"tag{i}", "service"))
        mem._graph.add_node(ident, "s2", datetime.now(UTC), capability_tags=(f"tag{i}", "service"))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    mem._graph.register_scan("s2")
    return mem


class TestCapabilityIntelligenceResult:
    def test_frozen(self):
        r = CapabilityIntelligenceResult(repo_id="r")
        with pytest.raises(AttributeError):
            r.repo_id = "changed"

    def test_counts(self):
        r = CapabilityIntelligenceResult(repo_id="r", capabilities=(
            RepositoryCapability.build("A"),
            RepositoryCapability.build("B"),
        ))
        assert r.capability_count == 2


class TestCapabilityEngineMetrics:
    def test_frozen(self):
        m = CapabilityEngineMetrics()
        with pytest.raises(AttributeError):
            m.total_time_ms = 1.0


class TestCapabilityDiagnostics:
    def test_frozen(self):
        d = CapabilityDiagnostics()
        with pytest.raises(AttributeError):
            d.all_succeeded = False

    def test_defaults(self):
        d = CapabilityDiagnostics()
        assert d.all_succeeded


class TestRepositoryCapabilityEngine:
    def test_analyze_returns_result(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        result = engine.analyze(mem)
        assert isinstance(result, CapabilityIntelligenceResult)
        assert result.repo_id == "repo-1"

    def test_analyze_discovers_capabilities(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        result = engine.analyze(mem)
        assert result.capability_count > 0

    def test_analyze_has_metrics(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        result = engine.analyze(mem)
        assert result.metrics is not None
        assert result.metrics.total_time_ms > 0

    def test_search_after_analyze(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        engine.analyze(mem)
        results = engine.search("service", mem)
        assert len(results) > 0

    def test_search_before_analyze_returns_empty(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        results = engine.search("service", mem)
        assert results == ()

    def test_find_capability_by_name(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        engine.analyze(mem)
        cap = engine.find_capability("Service0")
        assert cap is not None

    def test_find_capability_not_found(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        engine.analyze(mem)
        assert engine.find_capability("NonexistentXYZ") is None

    def test_duplicate_check(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        engine.analyze(mem)
        reports = engine.duplicate_check("Service1", ("tag1", "service"))
        assert isinstance(reports, tuple)

    @staticmethod
    def _cap_builder(name):
        from venruk.intelligence.capabilities.capability_models import RepositoryCapability
        return RepositoryCapability.build(name)

    def test_list_capabilities(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        engine.analyze(mem)
        caps = engine.list_capabilities()
        assert len(caps) > 0

    def test_capability_by_id(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        result = engine.analyze(mem)
        caps = result.capabilities
        if caps:
            cap = engine.capability(caps[0].capability_id)
            assert cap is not None

    def test_similar_capabilities_requires_analyze(self):
        engine = RepositoryCapabilityEngine()
        assert engine.similar_capabilities("unknown") == ()

    def test_capability_history(self):
        engine = RepositoryCapabilityEngine()
        mem = _populated_memory()
        result = engine.analyze(mem)
        if result.capabilities:
            hist = engine.capability_history(result.capabilities[0].capability_id)
            assert len(hist) >= 1
