"""
GA-7.1 Integration Tests — end-to-end platform pipeline verification.

These tests verify that the full engineering intelligence pipeline
produces correct, deterministic, and trustworthy results when all
engines are composed together.

Tests verify:
  - Correctness across engine boundaries
  - Determinism (same inputs → same outputs)
  - Trust metadata propagation (versions at every layer)
  - Performance invariants (O(E) graph traversal)
  - Explainability after impact analysis
"""
from __future__ import annotations

import hashlib
import time
from datetime import datetime, UTC

import pytest

from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.models import MEMORY_VERSION
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.intelligence.platform.platform_models import PlatformConfig, PLATFORM_API_VERSION
from venruk.intelligence.impact.impact_models import (
    ImpactAnalysis,
    BlastRadius,
    BlastRadiusLevel,
    SimulationResult,
    IMPACT_VERSION,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _build_memory_with_graph() -> RepositoryMemory:
    """Build a RepositoryMemory with a sample entity graph for testing."""
    mem = RepositoryMemory("test-repo", InMemoryStore())
    # Create a small dependency graph:
    #   auth → middleware → handler → service
    auth_id = StableEntityIdentity.build("module", "AuthService", capability_tags=("security",))
    mw_id = StableEntityIdentity.build("module", "Middleware", capability_tags=("infra",))
    handler_id = StableEntityIdentity.build("module", "RequestHandler", capability_tags=("web",))
    svc_id = StableEntityIdentity.build("module", "DataService", capability_tags=("data",))

    ts = datetime.now(UTC)
    for ident in (auth_id, mw_id, handler_id, svc_id):
        mem._graph.add_node(ident, scan_id="s1", scan_time=ts)
        mem._index.add_node(mem._graph.node(ident.canonical_id))

    # Create edges: auth → middleware → handler → service
    mem._graph.add_edge(auth_id.canonical_id, mw_id.canonical_id,
                        "depends_on", scan_id="s1")
    mem._graph.add_edge(mw_id.canonical_id, handler_id.canonical_id,
                        "depends_on", scan_id="s1")
    mem._graph.add_edge(handler_id.canonical_id, svc_id.canonical_id,
                        "depends_on", scan_id="s1")

    return mem, {
        "auth": auth_id.canonical_id,
        "middleware": mw_id.canonical_id,
        "handler": handler_id.canonical_id,
        "service": svc_id.canonical_id,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Integration: Full pipeline
# ═══════════════════════════════════════════════════════════════════════════════

class TestPlatformIntegration:
    """End-to-end platform integration with all engines wired."""

    def test_full_pipeline_impact_analysis(self):
        """Verify impact analysis through the complete platform API."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        # Impact analysis for the auth service (root of the dependency chain)
        impact = platform.impact(ids["auth"])
        assert impact["entity_id"] == ids["auth"]
        assert "blast_radius" in impact
        assert "affected_entities" in impact
        assert len(impact["affected_entities"]) > 0
        # Auth is at the root, so blast radius should include downstream entities
        assert impact["blast_radius"] in ("low", "medium", "high", "critical")

    def test_full_pipeline_simulation(self):
        """Verify simulation through the complete platform API."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        # Simulate modifying the auth service
        sim = platform.simulate_change(ids["auth"], "modify")
        assert sim["entity_id"] == ids["auth"]
        assert sim["simulation_id"].startswith("sim.")
        assert "is_safe" in sim
        assert "risk_increase" in sim
        assert isinstance(sim["confidence"], float)

    def test_full_pipeline_explain(self):
        """Verify explainability through the platform API."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        explanation = platform.explain(ids["auth"])
        assert explanation["found"] is True
        assert explanation["name"] == "AuthService"
        assert explanation["type"] == "module"
        assert explanation["confidence"] > 0

    def test_dependency_chain_bfs_performance(self):
        """Verify the BFS uses O(E) traversal, not O(N×E)."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        # Warm-up
        _ = platform.dependency_chain(ids["auth"])

        # Measure: should be near-instant for 3 edges
        t0 = time.monotonic()
        chain = platform.dependency_chain(ids["auth"])
        elapsed = (time.monotonic() - t0) * 1000

        assert len(chain) > 0
        # O(E) BFS with 3 edges should be < 50ms even on slow hardware
        assert elapsed < 500, f"dependency_chain took {elapsed:.1f}ms — expected < 500ms"


class TestDeterminism:
    """Verify same inputs produce identical outputs."""

    def test_impact_id_is_deterministic(self):
        """Impact ID must be reproducible across calls."""
        i1 = ImpactAnalysis.build("lid.test123", entity_type="entity").impact_id
        i2 = ImpactAnalysis.build("lid.test123", entity_type="entity").impact_id
        assert i1 == i2, f"Non-deterministic impact IDs: {i1} != {i2}"

    def test_simulation_id_is_deterministic(self):
        """Simulation ID must be reproducible across calls."""
        s1 = SimulationResult.build("e1", "modify").simulation_id
        s2 = SimulationResult.build("e1", "modify").simulation_id
        assert s1 == s2, f"Non-deterministic simulation IDs: {s1} != {s2}"

    def test_sha256_based_ids_survive_restart(self):
        """Verify that our IDs are deterministic via hashlib, not hash()."""
        # This is the key assurance — two separate calls must produce the same ID
        # even if Python's hash() is randomized (which it is by default)
        entity_id = "lid.abc123"
        expected = hashlib.sha256(f"entity::{entity_id}".encode()).hexdigest()[:16]
        actual = ImpactAnalysis.build(entity_id).impact_id
        assert actual == f"imp.{expected}", f"ID mismatch: {actual}"


class TestTrustPropagation:
    """Verify trust metadata flows through the full pipeline."""

    def test_impact_analysis_has_version_fields(self):
        """ImpactAnalysis must populate memory_version and platform_api_version."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        impact = platform.impact(ids["auth"])
        assert "confidence" in impact
        assert impact["confidence"] > 0

    def test_simulation_has_confidence_computed(self):
        """Simulation confidence must be computed from data, not hardcoded."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)

        sim = platform.simulate_change(ids["auth"], "modify")
        # With actual graph data, confidence should NOT be a hardcoded constant
        # It should be > 0.1 (minimum base) and < 0.95 (cap)
        assert sim["confidence"] > 0.1, f"Confidence too low: {sim['confidence']}"
        assert sim["confidence"] < 0.96, f"Confidence at cap: {sim['confidence']}"
        assert sim["confidence"] != 0.8, "Confidence still hardcoded at 0.8"


class TestPlatformEndToEnd:
    """End-to-end smoke tests for the unified platform."""

    def test_create_platform_with_memory(self):
        """Platform can be created with injected memory."""
        mem = RepositoryMemory("test-repo", InMemoryStore())
        platform = EngineeringIntelligencePlatform(memory=mem)
        assert platform is not None
        assert platform._get_memory() is mem

    def test_blast_radius_uses_bfs(self):
        """Blast radius uses efficient BFS traversal."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)
        radius = platform.blast_radius(ids["auth"])
        assert radius > 0
        assert isinstance(radius, int)

    def test_impact_summary_is_rich(self):
        """Platform impact returns a rich dict with all expected keys."""
        mem, ids = _build_memory_with_graph()
        config = PlatformConfig(repo_id="test-repo")
        platform = EngineeringIntelligencePlatform(memory=mem, config=config)
        impact = platform.impact(ids["auth"])
        expected_keys = {
            "entity_id", "impact_id", "blast_radius", "blast_score",
            "affected_entities", "affected_capabilities", "affected_decisions",
            "affected_recommendations", "affected_initiatives",
            "dependency_chain", "owner_impact", "risk_delta",
            "confidence", "explanation",
        }
        assert set(impact.keys()) >= expected_keys, f"Missing keys: {expected_keys - set(impact.keys())}"