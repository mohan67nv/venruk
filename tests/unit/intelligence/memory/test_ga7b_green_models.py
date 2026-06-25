"""GA-7B GREEN — MemoryNode / MemoryEdge / MemoryEntry / MemoryState / MemoryMergeResult."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.models import (
    MEMORY_VERSION, GRAPH_VERSION,
    MemoryNode, MemoryEdge, MemoryEntry, MemoryState, MemoryMergeResult,
)


def _identity(name="AuthService", etype="module"):
    return StableEntityIdentity.build(etype, name, repo_id="repo-1")


def _now():
    return datetime.now(UTC)


class TestMemoryNode:
    def test_frozen(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        with pytest.raises((AttributeError, TypeError)):
            n.entity_name = "changed"

    def test_node_id_equals_canonical_id(self):
        ident = _identity()
        n = MemoryNode.build(ident, "s1", _now())
        assert n.node_id == ident.canonical_id

    def test_initial_scan_count_one(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        assert n.scan_count == 1
        assert not n.is_persistent

    def test_updated_increments_scan_count(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        n2 = n.updated("s2", _now())
        assert n2.scan_count == 2
        assert n2.is_persistent

    def test_updated_preserves_first_seen(self):
        t1 = _now()
        n = MemoryNode.build(_identity(), "s1", t1)
        n2 = n.updated("s2", _now())
        assert n2.first_seen_scan == "s1"
        assert n2.first_seen_at == t1

    def test_updated_merges_capability_tags(self):
        n = MemoryNode.build(_identity(), "s1", _now(), capability_tags=("jwt",))
        n2 = n.updated("s2", _now(), capability_tags=("oauth",))
        assert "jwt" in n2.capability_tags
        assert "oauth" in n2.capability_tags

    def test_graph_version(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        assert n.graph_version == GRAPH_VERSION

    def test_lifespan_scans(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        n2 = n.updated("s2", _now())
        assert n2.lifespan_scans == 2


class TestMemoryEdge:
    def test_frozen(self):
        e = MemoryEdge.build("src", "tgt", "depends_on", "s1")
        with pytest.raises((AttributeError, TypeError)):
            e.relationship_type = "changed"

    def test_deterministic_id(self):
        e1 = MemoryEdge.build("src", "tgt", "depends_on", "s1")
        e2 = MemoryEdge.build("src", "tgt", "depends_on", "s1")
        assert e1.edge_id == e2.edge_id

    def test_different_scan_different_id(self):
        e1 = MemoryEdge.build("src", "tgt", "depends_on", "s1")
        e2 = MemoryEdge.build("src", "tgt", "depends_on", "s2")
        assert e1.edge_id != e2.edge_id

    def test_triple(self):
        e = MemoryEdge.build("src", "tgt", "owns", "s1")
        assert e.triple == ("src", "owns", "tgt")

    def test_graph_version(self):
        e = MemoryEdge.build("src", "tgt", "owns", "s1")
        assert e.graph_version == GRAPH_VERSION


class TestMemoryEntry:
    def test_frozen(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        entry = MemoryEntry.from_node(n, "s1", _now())
        with pytest.raises((AttributeError, TypeError)):
            entry.scan_id = "changed"

    def test_from_node_copies_fields(self):
        n = MemoryNode.build(_identity("PaymentService"), "scan-1", _now(),
                             capability_tags=("payments",))
        entry = MemoryEntry.from_node(n, "scan-1", _now())
        assert entry.node_id == n.node_id
        assert entry.entity_name == "PaymentService"
        assert "payments" in entry.capability_tags

    def test_deterministic_entry_id(self):
        n = MemoryNode.build(_identity(), "s1", _now())
        t = _now()
        e1 = MemoryEntry.from_node(n, "s1", t)
        e2 = MemoryEntry.from_node(n, "s1", t)
        assert e1.entry_id == e2.entry_id


class TestMemoryState:
    def test_frozen(self):
        state = MemoryState(repo_id="r")
        with pytest.raises((AttributeError, TypeError)):
            state.repo_id = "changed"

    def test_defaults(self):
        state = MemoryState(repo_id="repo-1")
        assert state.node_count == 0
        assert state.edge_count == 0
        assert state.scan_count == 0
        assert state.memory_version == MEMORY_VERSION
        assert state.graph_version == GRAPH_VERSION


class TestMemoryMergeResult:
    def test_frozen(self):
        r = MemoryMergeResult(scan_id="s1")
        with pytest.raises((AttributeError, TypeError)):
            r.scan_id = "changed"

    def test_total_changes(self):
        r = MemoryMergeResult(scan_id="s1", nodes_added=3, nodes_updated=2, edges_added=5)
        assert r.total_changes == 10
