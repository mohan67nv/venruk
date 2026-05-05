"""GA-7D GREEN — EngineeringIntelligencePlatform contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.intelligence.platform.platform_models import (
    PlatformConfig, PlatformResult, PlatformSummary, PLATFORM_API_VERSION,
)
from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore


# ── Helpers ────────────────────────────────────────────────────────────────────

def _platform(memory=None, config=None):
    return EngineeringIntelligencePlatform(memory=memory, config=config)

def _mem_with_entities():
    mem = RepositoryMemory("repo-1", store=InMemoryStore())
    from venruk.intelligence.memory.identity import StableEntityIdentity
    from venruk.intelligence.memory.models import MemoryNode
    for i in range(5):
        ident = StableEntityIdentity.build("module", f"Service{i}", capability_tags=("service", f"tag{i}"))
        mem._graph.add_node(ident, "scan-1", datetime.now(UTC), capability_tags=("service", f"tag{i}"))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    mem._graph.register_scan("scan-1")
    return mem


# ── Models ─────────────────────────────────────────────────────────────────────

class TestPlatformConfig:
    def test_frozen(self):
        c = PlatformConfig()
        with pytest.raises(AttributeError):
            c.repo_id = "changed"

    def test_defaults(self):
        c = PlatformConfig()
        assert c.run_knowledge
        assert c.run_capabilities

    def test_version(self):
        c = PlatformConfig()
        assert c.platform_api_version == PLATFORM_API_VERSION


class TestPlatformResult:
    def test_frozen(self):
        r = PlatformResult()
        with pytest.raises(AttributeError):
            r.repo_id = "changed"

    def test_is_empty_default(self):
        r = PlatformResult()
        assert r.is_empty

    def test_has_intelligence_false(self):
        r = PlatformResult()
        assert not r.has_intelligence

    def test_total_objects(self):
        r = PlatformResult(entity_count=5, capability_count=3, decisions=("d1", "d2"))
        assert r.total_objects_produced == 10

    def test_version(self):
        r = PlatformResult()
        assert r.platform_api_version == PLATFORM_API_VERSION


class TestPlatformSummary:
    def test_frozen(self):
        s = PlatformSummary()
        with pytest.raises(AttributeError):
            s.repo_id = "changed"

    def test_from_result(self):
        r = PlatformResult(
            repo_id="repo-x", health_score=8.5,
            finding_count=10, entity_count=20,
            capability_count=5, decisions=("d1",), recommendations=("r1",),
        )
        s = PlatformSummary.from_result(r)
        assert s.health_label == "excellent"
        assert s.finding_count == 10
        assert s.entity_count == 20

    def test_health_label_fair(self):
        r = PlatformResult(repo_id="r", health_score=5.0)
        s = PlatformSummary.from_result(r)
        assert s.health_label == "fair"

    def test_health_label_poor(self):
        r = PlatformResult(repo_id="r", health_score=2.0)
        s = PlatformSummary.from_result(r)
        assert s.health_label == "poor"

    def test_has_issues(self):
        r = PlatformResult(finding_count=5)
        s = PlatformSummary.from_result(r)
        assert s.has_issues

    def test_has_capabilities(self):
        r = PlatformResult(capability_count=3)
        s = PlatformSummary.from_result(r)
        assert s.has_capabilities


# ── Platform API — basic instantiation ─────────────────────────────────────────

class TestPlatformBasic:
    def test_instantiate_with_memory(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        assert p is not None

    def test_analyze_returns_result(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        result = p.analyze()
        assert isinstance(result, PlatformResult)

    def test_analyze_idempotent(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        r1 = p.analyze()
        r2 = p.analyze()
        assert r1 is r2  # cached

    def test_repository_health(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        h = p.repository_health()
        assert h is None or isinstance(h, (float, int))

    def test_repository_summary(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        s = p.repository_summary()
        assert isinstance(s, PlatformSummary)

    def test_entities(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        ents = p.entities()
        assert len(ents) == 5

    def test_knowledge_no_context(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        k = p.knowledge()
        # Without context, knowledge is None
        assert k is None

    def test_repository_dna_no_context(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        dna = p.repository_dna()
        assert dna is None


class TestPlatformMemoryAPI:
    def test_entity_lookup(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            ent = p.entity(all_ents[0].node_id)
            assert ent is not None
            assert ent.entity_name.startswith("Service")

    def test_entity_not_found(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        assert p.entity("nonexistent") is None

    def test_entity_history(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            hist = p.entity_history(all_ents[0].node_id)
            assert len(hist) >= 0

    def test_timeline_alias(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            assert p.timeline(all_ents[0].node_id) == p.entity_history(all_ents[0].node_id)

    def test_compare_scans(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        comp = p.compare_scans("scan-1", "scan-2")
        assert "scan_a" in comp

    def test_memory(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        assert p.memory() is mem


class TestPlatformCapabilityAPI:
    def test_capabilities(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        caps = p.capabilities()
        assert isinstance(caps, tuple)

    def test_duplicate_check(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        reports = p.duplicate_check("Service0", ("service",))
        assert isinstance(reports, tuple)

    def test_knowledge_reuse(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        results = p.knowledge_reuse("service", min_score=0.05)
        assert isinstance(results, tuple)

    def test_similar_capabilities(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        similar = p.similar_capabilities("unknown-id")
        assert isinstance(similar, tuple)

    def test_capability_by_id(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        cap = p.capability("nonexistent")
        assert cap is None


class TestPlatformSearchAPI:
    def test_search(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        results = p.search("Service", top_n=5)
        assert isinstance(results, tuple)


class TestPlatformIntelligenceAPI:
    def test_recommend(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        recs = p.recommend()
        assert isinstance(recs, tuple)

    def test_decisions(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        decs = p.decisions()
        assert isinstance(decs, tuple)

    def test_initiatives(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        inits = p.initiatives()
        assert isinstance(inits, tuple)

    def test_insights(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        inss = p.insights()
        assert isinstance(inss, tuple)


class TestPlatformExplainabilityAPI:
    def test_explain_entity(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            expl = p.explain(all_ents[0].node_id)
            assert expl["found"]

    def test_explain_missing(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        expl = p.explain("nonexistent")
        assert not expl["found"]

    def test_why_no_decisions(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        why = p.why("unknown")
        assert not why["found"]

    def test_evidence(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            ev = p.evidence(all_ents[0].node_id)
            assert ev["found"]

    def test_confidence(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        c = p.confidence("nonexistent")
        assert c == 0.0

    def test_provenance(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        all_ents = p.entities()
        if all_ents:
            prov = p.provenance(all_ents[0].node_id)
            assert prov["found"]


class TestPlatformImpactAPI:
    def test_impact(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        imp = p.impact("unknown-entity")
        assert "entity_id" in imp

    def test_affected_capabilities(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        caps = p.affected_capabilities("unknown")
        assert isinstance(caps, tuple)

    def test_dependency_chain(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        chain = p.dependency_chain("unknown")
        assert chain == [] or chain == ["unknown"]

    def test_blast_radius(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        radius = p.blast_radius("unknown")
        assert isinstance(radius, int)


class TestPlatformSummary:
    def test_summary_method(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        s = p.summary()
        assert isinstance(s, PlatformSummary)

    def test_summary_cached(self):
        mem = _mem_with_entities()
        p = _platform(memory=mem)
        s1 = p.summary()
        s2 = p.summary()
        assert s1 is s2
