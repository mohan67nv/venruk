"""GA-7C GREEN — RepositorySearchEngine."""
from __future__ import annotations
import pytest
from venruk.intelligence.capabilities.search import RepositorySearchEngine, SearchResult
from venruk.intelligence.capabilities.capability_models import RepositoryCapability
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.memory.identity import StableEntityIdentity
from datetime import datetime, UTC


class TestSearchResult:
    def test_frozen(self):
        r = SearchResult(
            result_id="sr.1", query="auth", matched_type="capability",
            matched_id="x", matched_name="AuthService", relevance_score=0.9,
        )
        with pytest.raises(AttributeError):
            r.relevance_score = 0.0


class TestRepositorySearchEngine:
    def test_search_returns_results(self):
        engine = RepositorySearchEngine()
        cat = CapabilityCatalog()
        cat.add(RepositoryCapability.build("AuthenticationService",
            category="authentication", tags=("jwt",)))
        results = engine.search("authentication", cat)
        assert len(results) > 0

    def test_search_highest_score_first_for_exact_match(self):
        engine = RepositorySearchEngine()
        cat = CapabilityCatalog()
        cat.add(RepositoryCapability.build("CachingService", category="caching"))
        cat.add(RepositoryCapability.build("AuthenticationService", category="authentication"))
        results = engine.search("authentication", cat)
        if len(results) >= 1:
            assert results[0].matched_name == "AuthenticationService"

    def test_search_entity_dimension(self):
        engine = RepositorySearchEngine()
        mem = RepositoryMemory("r", store=InMemoryStore())
        ident = StableEntityIdentity.build("module", "AuthService")
        mem._graph.add_node(ident, "s1", datetime.now(UTC))
        mem._index.add_node(mem._graph.node(ident.canonical_id))
        mem._graph.register_scan("s1")
        cat = CapabilityCatalog()
        results = engine.search("auth", cat, memory=mem, search_types=("entity",))
        assert len(results) > 0

    def test_search_no_results_for_missing(self):
        engine = RepositorySearchEngine()
        cat = CapabilityCatalog()
        results = engine.search("nonexistent_capability_xyz", cat, min_score=0.5)
        assert len(results) == 0

    def test_search_result_has_evidence(self):
        engine = RepositorySearchEngine()
        cat = CapabilityCatalog()
        cat.add(RepositoryCapability.build("AuthService", category="authentication", tags=("jwt",)))
        results = engine.search("auth", cat)
        if results:
            assert len(results[0].evidence) > 0
