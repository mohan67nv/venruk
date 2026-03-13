"""GA-7B GREEN — PersistentSemanticGraph contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.graph import PersistentSemanticGraph
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.models import MemoryState


def _ident(name, etype="module"):
    return StableEntityIdentity.build(etype, name, repo_id="r")


def _now():
    return datetime.now(UTC)


class TestPersistentSemanticGraph:
    def test_initial_state_empty(self):
        g = PersistentSemanticGraph()
        assert g.node_count == 0
        assert g.edge_count == 0
        assert g.scan_history == ()

    def test_add_node_returns_memory_node(self):
        g = PersistentSemanticGraph()
        node = g.add_node(_ident("Auth"), "s1", _now())
        assert node.node_id == _ident("Auth").canonical_id

    def test_add_node_idempotent_for_same_entity(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        g.add_node(_ident("Auth"), "s2", _now())
        assert g.node_count == 1

    def test_add_node_increments_scan_count(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        g.add_node(_ident("Auth"), "s2", _now())
        node = g.node(_ident("Auth").canonical_id)
        assert node.scan_count == 2

    def test_add_different_nodes(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        g.add_node(_ident("Payment"), "s1", _now())
        assert g.node_count == 2

    def test_add_edge_appends(self):
        g = PersistentSemanticGraph()
        a = g.add_node(_ident("A"), "s1", _now())
        b = g.add_node(_ident("B"), "s1", _now())
        g.add_edge(a.node_id, b.node_id, "depends_on", "s1")
        g.add_edge(a.node_id, b.node_id, "depends_on", "s2")
        assert g.edge_count == 2  # append-only: two edges for two scans

    def test_entries_created_per_node_observation(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        g.add_node(_ident("Auth"), "s2", _now())
        entries = g.entries_for_node(_ident("Auth").canonical_id)
        assert len(entries) == 2

    def test_register_scan(self):
        g = PersistentSemanticGraph()
        g.register_scan("scan-1")
        g.register_scan("scan-2")
        g.register_scan("scan-1")  # idempotent
        assert len(g.scan_history) == 2

    def test_node_lookup_by_id(self):
        g = PersistentSemanticGraph()
        ident = _ident("Auth")
        g.add_node(ident, "s1", _now())
        assert g.node(ident.canonical_id) is not None
        assert g.node("nonexistent") is None

    def test_snapshot_is_immutable_copy(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        snap = g.snapshot()
        # Mutation of graph after snapshot should not affect snapshot
        g.add_node(_ident("Payment"), "s2", _now())
        assert snap.node_count == 1
        assert g.node_count == 2

    def test_snapshot_contains_all_nodes(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("A"), "s1", _now())
        g.add_node(_ident("B"), "s1", _now())
        snap = g.snapshot()
        assert snap.node_count == 2

    def test_snapshot_node_lookup(self):
        g = PersistentSemanticGraph()
        ident = _ident("Auth")
        g.add_node(ident, "s1", _now())
        snap = g.snapshot()
        assert snap.node(ident.canonical_id) is not None

    def test_snapshot_neighbors(self):
        g = PersistentSemanticGraph()
        a = g.add_node(_ident("A"), "s1", _now())
        b = g.add_node(_ident("B"), "s1", _now())
        g.add_edge(a.node_id, b.node_id, "depends_on", "s1")
        snap = g.snapshot()
        neighbors = snap.neighbors(a.node_id)
        assert len(neighbors) == 1
        assert neighbors[0].node_id == b.node_id

    def test_to_state_roundtrip(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now())
        g.add_node(_ident("Pay"), "s1", _now())
        state = g.to_state("repo-1")
        g2 = PersistentSemanticGraph.from_state(state)
        assert g2.node_count == 2

    def test_capability_tags_merged_on_update(self):
        g = PersistentSemanticGraph()
        g.add_node(_ident("Auth"), "s1", _now(), capability_tags=("jwt",))
        g.add_node(_ident("Auth"), "s2", _now(), capability_tags=("oauth",))
        node = g.node(_ident("Auth").canonical_id)
        assert "jwt" in node.capability_tags
        assert "oauth" in node.capability_tags
