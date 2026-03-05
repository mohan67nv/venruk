"""GA-7B GREEN — SemanticIndex contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.index import SemanticIndex
from venruk.intelligence.memory.models import MemoryNode


def _ident(name, etype="module", caps=()):
    return StableEntityIdentity.build(etype, name, capability_tags=caps)


def _node(name, etype="module", caps=(), tags=()):
    from datetime import datetime, UTC
    ident = _ident(name, etype, caps)
    return MemoryNode.build(ident, "scan-1", datetime.now(UTC),
                            capability_tags=caps, tags=tags)


class TestSemanticIndex:
    def test_empty_index(self):
        idx = SemanticIndex()
        assert idx.node_count == 0
        assert idx.by_id("nope") is None

    def test_add_node_and_retrieve_by_id(self):
        idx = SemanticIndex()
        n = _node("Auth")
        idx.add_node(n)
        assert idx.by_id(n.node_id) is n

    def test_by_logical_id(self):
        idx = SemanticIndex()
        n = _node("Auth")
        idx.add_node(n)
        assert idx.by_logical_id(n.identity.logical_id) is n

    def test_by_type(self):
        idx = SemanticIndex()
        m = _node("Auth", etype="module")
        s = _node("PayService", etype="service")
        idx.add_node(m)
        idx.add_node(s)
        modules = idx.by_type("module")
        assert len(modules) == 1
        assert modules[0].entity_name == "Auth"

    def test_by_capability(self):
        idx = SemanticIndex()
        n = _node("Auth", caps=("jwt",))
        idx.add_node(n)
        results = idx.by_capability("jwt")
        assert len(results) == 1

    def test_by_owner_tag_prefix(self):
        idx = SemanticIndex()
        n = _node("Auth", caps=("owner:alice",))
        idx.add_node(n)
        results = idx.by_owner("alice")
        assert len(results) == 1

    def test_by_pattern_tag_prefix(self):
        idx = SemanticIndex()
        n = _node("Auth", caps=("pattern:singleton",))
        idx.add_node(n)
        results = idx.by_pattern("singleton")
        assert len(results) == 1

    def test_by_architecture_tag_prefix(self):
        idx = SemanticIndex()
        n = _node("Auth", caps=("arch:layered",))
        idx.add_node(n)
        results = idx.by_architecture("layered")
        assert len(results) == 1

    def test_by_semantic_id(self):
        idx = SemanticIndex()
        n = _node("Auth", caps=("jwt",))
        idx.add_node(n)
        results = idx.by_semantic_id(n.identity.semantic_id)
        assert len(results) == 1

    def test_all_capability_tags_sorted(self):
        idx = SemanticIndex()
        idx.add_node(_node("A", caps=("zzz",)))
        idx.add_node(_node("B", caps=("aaa",)))
        tags = idx.all_capability_tags()
        assert tags == tuple(sorted(tags))

    def test_all_owners(self):
        idx = SemanticIndex()
        idx.add_node(_node("A", caps=("owner:bob",)))
        idx.add_node(_node("B", caps=("owner:alice",)))
        owners = idx.all_owners()
        assert "alice" in owners
        assert "bob" in owners

    def test_update_node_replaces_in_index(self):
        idx = SemanticIndex()
        n = _node("Auth")
        idx.add_node(n)
        updated = n.updated("s2", datetime.now(UTC))
        idx.add_node(updated)
        assert idx.node_count == 1
        assert idx.by_id(n.node_id).scan_count == 2

    def test_node_count_correct(self):
        idx = SemanticIndex()
        for i in range(5):
            idx.add_node(_node(f"Entity{i}"))
        assert idx.node_count == 5
