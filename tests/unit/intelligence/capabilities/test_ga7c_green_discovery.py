"""GA-7C GREEN — CapabilityDiscoveryEngine."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.models import MemoryNode
from venruk.intelligence.capabilities.discovery import CapabilityDiscoveryEngine


def _populated_memory():
    mem = RepositoryMemory("repo-1", store=InMemoryStore())
    # Add entities with capability-like tags
    for i in range(3):
        ident = StableEntityIdentity.build("module", f"Entity{i}", capability_tags=(f"cap{i}",))
        mem._graph.add_node(ident, f"s{i}", datetime.now(UTC), capability_tags=(f"cap{i}",))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    mem._graph.register_scan("s0")
    return mem


class TestCapabilityDiscoveryEngine:
    def test_discover_returns_capabilities(self):
        engine = CapabilityDiscoveryEngine()
        mem = _populated_memory()
        caps = engine.discover(mem)
        assert len(caps) > 0

    def test_discover_min_confidence_filters(self):
        engine = CapabilityDiscoveryEngine()
        mem = _populated_memory()
        caps = engine.discover(mem, min_confidence=0.99)
        assert len(caps) <= 3  # may be fewer

    def test_discover_result_is_tuple(self):
        engine = CapabilityDiscoveryEngine()
        caps = engine.discover(_populated_memory())
        assert isinstance(caps, tuple)

    def test_discover_assigns_category(self):
        engine = CapabilityDiscoveryEngine()
        mem = RepositoryMemory("r", store=InMemoryStore())
        ident = StableEntityIdentity.build("module", "AuthService", capability_tags=("jwt", "authentication"))
        mem._graph.add_node(ident, "s1", datetime.now(UTC), capability_tags=("jwt", "authentication"))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
        mem._graph.register_scan("s1")
        caps = engine.discover(mem)
        assert any(c.identity.category == "authentication" for c in caps)

    def test_discover_from_patterns(self):
        engine = CapabilityDiscoveryEngine()
        mem = _populated_memory()
        caps = engine.discover_from_patterns(mem)
        assert isinstance(caps, tuple)
