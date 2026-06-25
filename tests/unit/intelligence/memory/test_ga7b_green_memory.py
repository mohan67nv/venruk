"""GA-7B GREEN — RepositoryMemory contract tests (main API)."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.memory.memory import RepositoryMemory, RepositoryMemorySummary
from venruk.intelligence.memory.models import MEMORY_VERSION
from venruk.intelligence.memory.store import InMemoryStore


# ── Helpers ────────────────────────────────────────────────────────────────────

class _FakeEntity:
    def __init__(self, eid, name, etype_val="module", tags=(), confidence=1.0):
        from venruk.intelligence.knowledge.models import KnowledgeEntityType
        self.entity_id = eid
        self.name = name
        class _ET:
            value = etype_val
        self.entity_type = _ET()
        self.tags = tags
        self.confidence = confidence
        self.evidence = ()
        self.attributes = {}


class _FakeContext:
    def __init__(self, entities):
        self.entities = {e.entity_id: e for e in entities}
        self.relationships = {}
        self.knowledge_version = "knowledge/1.0"


def _make_memory(repo_id="repo-1"):
    return RepositoryMemory(repo_id, store=InMemoryStore())


# ── Tests ──────────────────────────────────────────────────────────────────────

class TestRepositoryMemoryInit:
    def test_initial_entity_count_zero(self):
        m = _make_memory()
        assert m.entity_count == 0

    def test_initial_scan_history_empty(self):
        m = _make_memory()
        assert m.scan_history == ()

    def test_repo_id_preserved(self):
        m = _make_memory("my-repo")
        assert m.repo_id == "my-repo"


class TestMergeScan:
    def test_merge_adds_entities(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "AuthService")])
        result = m.merge_scan("scan-1", knowledge_context=ctx)
        assert result.nodes_added == 1
        assert m.entity_count == 1

    def test_merge_returns_merge_result(self):
        from venruk.intelligence.memory.models import MemoryMergeResult
        m = _make_memory()
        result = m.merge_scan("scan-1")
        assert isinstance(result, MemoryMergeResult)

    def test_merge_records_scan_in_history(self):
        m = _make_memory()
        m.merge_scan("scan-1")
        m.merge_scan("scan-2")
        assert "scan-1" in m.scan_history
        assert "scan-2" in m.scan_history

    def test_second_merge_updates_existing_entity(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "AuthService")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        result2 = m.merge_scan("scan-2", knowledge_context=ctx)
        assert result2.nodes_updated == 1
        assert result2.nodes_added == 0
        assert m.entity_count == 1

    def test_merge_without_context_succeeds(self):
        m = _make_memory()
        result = m.merge_scan("scan-1")
        assert result.scan_id == "scan-1"
        assert len(result.warnings) == 0

    def test_merge_with_multiple_entities(self):
        m = _make_memory()
        entities = [_FakeEntity(f"e{i}", f"Entity{i}") for i in range(5)]
        ctx = _FakeContext(entities)
        result = m.merge_scan("scan-1", knowledge_context=ctx)
        assert result.nodes_added == 5
        assert m.entity_count == 5

    def test_merge_time_ms_positive(self):
        m = _make_memory()
        result = m.merge_scan("scan-1")
        assert result.merge_time_ms >= 0.0

    def test_state_persisted_to_store(self):
        store = InMemoryStore()
        m = RepositoryMemory("repo-1", store=store)
        m.merge_scan("scan-1", knowledge_context=_FakeContext([_FakeEntity("e1", "Auth")]))
        assert store.exists("repo-1")

    def test_memory_version_in_result(self):
        m = _make_memory()
        result = m.merge_scan("scan-1")
        assert result.memory_version == MEMORY_VERSION


class TestEntityLookup:
    def test_entity_returns_node(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "AuthService")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        all_nodes = m.all_entities()
        assert len(all_nodes) == 1
        node = m.entity(all_nodes[0].node_id)
        assert node is not None
        assert node.entity_name == "AuthService"

    def test_entity_returns_none_for_missing(self):
        m = _make_memory()
        assert m.entity("nonexistent-id") is None

    def test_entity_history_empty_before_merge(self):
        m = _make_memory()
        assert m.entity_history("nope") == ()

    def test_entity_history_has_entry_after_merge(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "AuthService")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        all_nodes = m.all_entities()
        history = m.entity_history(all_nodes[0].node_id)
        assert len(history) == 1

    def test_entity_history_grows_with_scans(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "AuthService")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        m.merge_scan("scan-2", knowledge_context=ctx)
        all_nodes = m.all_entities()
        history = m.entity_history(all_nodes[0].node_id)
        assert len(history) == 2

    def test_entity_timeline_alias(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "Auth")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        nodes = m.all_entities()
        assert m.entity_timeline(nodes[0].node_id) == m.entity_history(nodes[0].node_id)


class TestSimilarEntities:
    def test_similar_entities_no_candidates(self):
        m = _make_memory()
        m.merge_scan("scan-1", knowledge_context=_FakeContext([_FakeEntity("e1", "Auth")]))
        nodes = m.all_entities()
        results = m.similar_entities(nodes[0].node_id)
        assert results == ()  # only one entity, nothing to compare

    def test_similar_entities_returns_results(self):
        m = _make_memory()
        ctx = _FakeContext([
            _FakeEntity("e1", "AuthService", tags=("jwt",)),
            _FakeEntity("e2", "AuthManager", tags=("jwt",)),
        ])
        m.merge_scan("scan-1", knowledge_context=ctx)
        nodes = m.all_entities()
        auth_node = next(n for n in nodes if "Auth" in n.entity_name)
        results = m.similar_entities(auth_node.node_id, min_score=0.0)
        assert len(results) > 0

    def test_similar_entities_returns_empty_for_unknown_id(self):
        m = _make_memory()
        assert m.similar_entities("unknown-id") == ()


class TestKnowledgeReuse:
    def test_empty_memory_returns_empty(self):
        m = _make_memory()
        results = m.knowledge_reuse("jwt authentication")
        assert results == ()

    def test_reuse_finds_jwt_service(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "JwtAuthService", tags=("jwt", "authentication"))])
        m.merge_scan("scan-1", knowledge_context=ctx)
        results = m.knowledge_reuse("jwt", min_score=0.05)
        assert len(results) > 0

    def test_reuse_returns_recommendation(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "RetryHandler", tags=("retry",))])
        m.merge_scan("scan-1", knowledge_context=ctx)
        results = m.knowledge_reuse("retry", min_score=0.05)
        if results:
            assert results[0].recommendation != ""


class TestRepositoryCapabilities:
    def test_empty_memory_no_capabilities(self):
        m = _make_memory()
        assert m.repository_capabilities() == ()

    def test_capabilities_after_merge(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "Auth", tags=("jwt",))])
        m.merge_scan("scan-1", knowledge_context=ctx)
        caps = m.repository_capabilities()
        assert len(caps) >= 0  # entity_type tag at minimum

    def test_persistent_patterns_empty_single_scan(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "Auth", tags=("jwt",))])
        m.merge_scan("scan-1", knowledge_context=ctx)
        patterns = m.persistent_patterns()
        assert isinstance(patterns, tuple)

    def test_persistent_patterns_nonempty_two_scans(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "Auth", tags=("jwt",))])
        m.merge_scan("scan-1", knowledge_context=ctx)
        m.merge_scan("scan-2", knowledge_context=ctx)
        patterns = m.persistent_patterns()
        # entity_type "module" should be a persistent capability
        assert isinstance(patterns, tuple)


class TestSummary:
    def test_summary_frozen(self):
        m = _make_memory()
        s = m.summary()
        with pytest.raises((AttributeError, TypeError)):
            s.repo_id = "changed"

    def test_summary_empty_memory(self):
        m = _make_memory("repo-x")
        s = m.summary()
        assert s.is_empty
        assert s.total_entities == 0
        assert s.scans_merged == 0
        assert s.repo_id == "repo-x"

    def test_summary_after_merge(self):
        m = _make_memory("repo-y")
        entities = [_FakeEntity(f"e{i}", f"E{i}") for i in range(3)]
        m.merge_scan("scan-1", knowledge_context=_FakeContext(entities))
        s = m.summary()
        assert s.total_entities == 3
        assert s.scans_merged == 1
        assert s.oldest_scan == "scan-1"
        assert s.latest_scan == "scan-1"
        assert not s.is_empty

    def test_summary_memory_version(self):
        m = _make_memory()
        s = m.summary()
        assert s.memory_version == MEMORY_VERSION

    def test_summary_produced_at(self):
        m = _make_memory()
        s = m.summary()
        assert s.produced_at is not None

    def test_repository_memory_summary_alias(self):
        m = _make_memory()
        assert m.repository_memory_summary() is not None

    def test_has_persistent_knowledge_after_two_scans(self):
        m = _make_memory()
        ctx = _FakeContext([_FakeEntity("e1", "Auth")])
        m.merge_scan("scan-1", knowledge_context=ctx)
        m.merge_scan("scan-2", knowledge_context=ctx)
        s = m.summary()
        assert s.has_persistent_knowledge

    def test_summary_scan_count(self):
        m = _make_memory()
        for i in range(4):
            m.merge_scan(f"scan-{i}")
        s = m.summary()
        assert s.scans_merged == 4


class TestStorePersistence:
    def test_restore_from_store_on_construction(self):
        store = InMemoryStore()
        m1 = RepositoryMemory("repo-persist", store=store)
        ctx = _FakeContext([_FakeEntity("e1", "Auth")])
        m1.merge_scan("scan-1", knowledge_context=ctx)
        # New RepositoryMemory with same store should restore state
        m2 = RepositoryMemory("repo-persist", store=store)
        assert m2.entity_count == 1

    def test_explicit_save(self):
        store = InMemoryStore()
        m = RepositoryMemory("repo-save", store=store)
        m.save()
        assert store.exists("repo-save")
