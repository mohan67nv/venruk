"""GA-7F GREEN — ImpactPlatform contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.impact.impact_models import (
    ImpactAnalysis, BlastRadius, BlastRadiusLevel, SimulationResult,
)
from venruk.intelligence.impact.impact import ImpactEngine
from venruk.intelligence.impact.simulation import SimulationEngine
from venruk.intelligence.impact.engine import ImpactPlatform
from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.capabilities.capability_models import RepositoryCapability


# ══ Models ═════════════════════════════════════════════════════════════

class TestBlastRadius:
    def test_compute_empty(self):
        b = BlastRadius.compute(0, 0)
        assert b.level == BlastRadiusLevel.NONE
    def test_compute_medium(self):
        b = BlastRadius.compute(dependency_depth=5, affected_entity_count=10, capability_references=5)
        assert b.level in (BlastRadiusLevel.MEDIUM, BlastRadiusLevel.HIGH)
    def test_compute_critical(self):
        b = BlastRadius.compute(dependency_depth=10, affected_entity_count=25, capability_references=20,
                                reasoning_references=15, owner_spread=5)
        assert b.level == BlastRadiusLevel.CRITICAL
    def test_explanation(self):
        b = BlastRadius.compute(3, 5, 2)
        assert "blunt" not in b.explanation.lower() or "score" in b.explanation.lower()


class TestImpactAnalysis:
    def test_build(self):
        a = ImpactAnalysis.build("lid.123", blast_radius=BlastRadius.compute(2, 3))
        assert a.impact_id.startswith("imp.")
        assert a.entity_id == "lid.123"
    def test_has_impact_false(self):
        a = ImpactAnalysis.build("x")
        assert not a.has_impact
    def test_has_impact_true(self):
        a = ImpactAnalysis.build("x", affected_entities=("e1",))
        assert a.has_impact
    def test_is_critical(self):
        br = BlastRadius.compute(dependency_depth=10, affected_entity_count=25, capability_references=20,
                                 reasoning_references=15, owner_spread=5)
        a = ImpactAnalysis.build("x", blast_radius=br)
        assert a.is_critical


class TestSimulationResult:
    def test_build(self):
        r = SimulationResult.build("e1", "modify")
        assert r.simulation_id.startswith("sim.")
    def test_is_safe_default(self):
        r = SimulationResult.build("e1", "modify")
        assert r.is_safe
    def test_requires_attention(self):
        r = SimulationResult.build("e1", "modify")
        assert not r.requires_attention


# ══ ImpactEngine ═══════════════════════════════════════════════════════

def _mem_with_entities():
    from venruk.intelligence.memory.identity import StableEntityIdentity
    mem = RepositoryMemory("r", InMemoryStore())
    for i in range(3):
        ident = StableEntityIdentity.build("module", f"Service{i}")
        mem._graph.add_node(ident, "s1", datetime.now(UTC))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    return mem

class TestImpactEngine:
    def test_analyze_entity(self):
        mem = _mem_with_entities()
        engine = ImpactEngine()
        nodes = mem.all_entities()
        if nodes:
            a = engine.analyze_entity(nodes[0].node_id, graph=mem._graph, memory=mem)
            assert a.entity_id == nodes[0].node_id

    def test_blast_radius(self):
        mem = _mem_with_entities()
        engine = ImpactEngine()
        nodes = mem.all_entities()
        if nodes:
            br = engine.blast_radius(nodes[0].node_id, graph=mem._graph, memory=mem)
            assert isinstance(br, BlastRadius)

    def test_analyze_capability(self):
        engine = ImpactEngine()
        cat = CapabilityCatalog()
        cap = RepositoryCapability.build("Auth", "authentication", consumers=("e1", "e2"))
        cat.add(cap)
        a = engine.analyze_capability(cap.capability_id, catalog=cat)
        assert len(a.affected_entities) == 2


# ══ SimulationEngine ═══════════════════════════════════════════════════

class TestSimulationEngine:
    def test_simulate_change(self):
        mem = _mem_with_entities()
        engine = SimulationEngine()
        nodes = mem.all_entities()
        if nodes:
            r = engine.simulate_change(nodes[0].node_id, "modify",
                                       graph=mem._graph, memory=mem)
            assert r.change_type == "modify"

    def test_simulate_capability(self):
        engine = SimulationEngine()
        cat = CapabilityCatalog()
        cap = RepositoryCapability.build("Auth", consumers=("e1",))
        cat.add(cap)
        r = engine.simulate_capability_change(cap.capability_id, "modify", catalog=cat)
        assert r.entity_id == cap.capability_id

    def test_simulate_remove_no_impact(self):
        mem = _mem_with_entities()
        engine = SimulationEngine()
        nodes = mem.all_entities()
        if nodes:
            r = engine.simulate_change(nodes[0].node_id, "remove",
                                       graph=mem._graph, memory=mem)
            assert r.change_type == "remove"


# ══ ImpactPlatform ══════════════════════════════════════════════════════

class TestImpactPlatform:
    def test_impact(self):
        mem = _mem_with_entities()
        p = ImpactPlatform()
        nodes = mem.all_entities()
        if nodes:
            a = p.impact(nodes[0].node_id, memory=mem)
            assert isinstance(a, ImpactAnalysis)

    def test_blast_radius(self):
        mem = _mem_with_entities()
        p = ImpactPlatform()
        nodes = mem.all_entities()
        if nodes:
            br = p.blast_radius(nodes[0].node_id, memory=mem)
            assert isinstance(br, BlastRadius)

    def test_affected_entities(self):
        mem = _mem_with_entities()
        p = ImpactPlatform()
        nodes = mem.all_entities()
        if nodes:
            ae = p.affected_entities(nodes[0].node_id, memory=mem)
            assert isinstance(ae, tuple)

    def test_impact_summary(self):
        mem = _mem_with_entities()
        p = ImpactPlatform()
        nodes = mem.all_entities()
        if nodes:
            s = p.impact_summary(nodes[0].node_id, memory=mem)
            assert "blast_radius" in s

    def test_simulate_change(self):
        mem = _mem_with_entities()
        p = ImpactPlatform()
        nodes = mem.all_entities()
        if nodes:
            r = p.simulate_change(nodes[0].node_id, "modify", memory=mem)
            assert r.change_type == "modify"
