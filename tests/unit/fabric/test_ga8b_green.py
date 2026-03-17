"""GA-8B GREEN — Organization Knowledge Federation contract tests.

Validates the complete federation pipeline: real RepositoryMemory → federation
→ OrganizationEntity with full provenance. Also validates conflict detection,
identity resolution, and federation result contracts.
"""
from __future__ import annotations

import pytest
from datetime import datetime, UTC

from venruk.platform import PlatformResult, PlatformScope, PlatformVersion, PlatformConfidence
from venruk.fabric.knowledge import (
    KnowledgeSource,
    OrganizationEntity,
    KnowledgeConflict,
    KnowledgeFederationResult,
    OrganizationKnowledgeSnapshot,
    ConflictType,
    KNOWLEDGE_FEDERATION_VERSION,
)
from venruk.fabric.knowledge_engine import KnowledgeFederationEngine


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════

def _make_repo_memory(repo_id: str, entities: list[tuple[str, str]]):
    """Build a RepositoryMemory with the given (type, name) entities."""
    from venruk.intelligence.memory.memory import RepositoryMemory
    from venruk.intelligence.memory.store import InMemoryStore
    from venruk.intelligence.memory.identity import StableEntityIdentity
    mem = RepositoryMemory(repo_id, InMemoryStore())
    ts = datetime.now(UTC)
    for etype, ename in entities:
        ident = StableEntityIdentity.build(etype, ename)
        mem._graph.add_node(ident, scan_id=f"scan-{repo_id}", scan_time=ts)
        mem._index.add_node(mem._graph.node(ident.canonical_id))
    return mem


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeSource
# ══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeSource:
    def test_frozen(self):
        s = KnowledgeSource(repo_id="r1", entity_id="e1")
        with pytest.raises(Exception):
            s.repo_id = "changed"

    def test_default_confidence(self):
        s = KnowledgeSource(repo_id="r1", entity_id="e1")
        assert s.confidence == 1.0

    def test_capability_tags(self):
        s = KnowledgeSource(
            repo_id="r1", entity_id="e1",
            capability_tags=("auth", "jwt"),
        )
        assert "auth" in s.capability_tags

    def test_is_fresh_no_date(self):
        s = KnowledgeSource(repo_id="r1", entity_id="e1")
        assert not s.is_fresh

    def test_is_fresh_recent(self):
        s = KnowledgeSource(
            repo_id="r1", entity_id="e1",
            last_seen_at=datetime.now(UTC),
        )
        assert s.is_fresh


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationEntity
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationEntity:
    def test_inherits_platform_result(self):
        e = OrganizationEntity.build("AuthService", "module", ())
        assert isinstance(e, PlatformResult)

    def test_frozen(self):
        e = OrganizationEntity.build("AuthService", "module", ())
        with pytest.raises(Exception):
            e.entity_name = "changed"

    def test_org_entity_id_deterministic(self):
        s = KnowledgeSource(repo_id="r1", entity_id="e1")
        e1 = OrganizationEntity.build("AuthService", "module", (s,), org_id="acme")
        e2 = OrganizationEntity.build("AuthService", "module", (s,), org_id="acme")
        assert e1.org_entity_id == e2.org_entity_id

    def test_aggregate_confidence(self):
        sources = (
            KnowledgeSource(repo_id="r1", entity_id="e1", confidence=0.9),
            KnowledgeSource(repo_id="r2", entity_id="e2", confidence=0.7),
        )
        e = OrganizationEntity.build("AuthService", "module", sources)
        assert abs(e.aggregate_confidence - 0.8) < 0.01

    def test_is_shared(self):
        sources = (
            KnowledgeSource(repo_id="r1", entity_id="e1"),
            KnowledgeSource(repo_id="r2", entity_id="e2"),
        )
        e = OrganizationEntity.build("AuthService", "module", sources)
        assert e.is_shared

    def test_not_shared_single_source(self):
        e = OrganizationEntity.build(
            "AuthService", "module",
            (KnowledgeSource(repo_id="r1", entity_id="e1"),)
        )
        assert not e.is_shared

    def test_repo_ids(self):
        sources = (
            KnowledgeSource(repo_id="repo-1", entity_id="e1"),
            KnowledgeSource(repo_id="repo-2", entity_id="e2"),
            KnowledgeSource(repo_id="repo-1", entity_id="e3"),  # duplicate repo
        )
        e = OrganizationEntity.build("Auth", "module", sources)
        assert e.repository_count == 3
        assert set(e.repo_ids) == {"repo-1", "repo-2"}

    def test_capability_tags_merged(self):
        sources = (
            KnowledgeSource(repo_id="r1", entity_id="e1", capability_tags=("auth",)),
            KnowledgeSource(repo_id="r2", entity_id="e2", capability_tags=("jwt", "auth")),
        )
        e = OrganizationEntity.build("Auth", "module", sources)
        assert "auth" in e.capability_tags
        assert "jwt" in e.capability_tags

    def test_has_platform_version(self):
        e = OrganizationEntity.build("Auth", "module", ())
        assert isinstance(e.version, PlatformVersion)
        assert e.version.engine_version == KNOWLEDGE_FEDERATION_VERSION

    def test_has_platform_confidence(self):
        s = KnowledgeSource(repo_id="r1", entity_id="e1", confidence=0.85)
        e = OrganizationEntity.build("Auth", "module", (s,))
        assert isinstance(e.confidence, PlatformConfidence)
        assert abs(e.confidence.score - 0.85) < 0.01


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeConflict
# ══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeConflict:
    def test_frozen(self):
        c = KnowledgeConflict.build(
            "Auth", "module", ConflictType.DUPLICATE,
            (KnowledgeSource(repo_id="r1", entity_id="e1"),)
        )
        with pytest.raises(Exception):
            c.entity_name = "changed"

    def test_build(self):
        c = KnowledgeConflict.build(
            "AuthService", "module", ConflictType.SAME_NAME_DIFFERENT_TYPE,
            (KnowledgeSource(repo_id="r1", entity_id="e1"),),
        )
        assert c.entity_name == "AuthService"
        assert c.conflict_type == ConflictType.SAME_NAME_DIFFERENT_TYPE.value
        assert c.identity.startswith("kconflict.")

    def test_deterministic_id(self):
        sources = (KnowledgeSource(repo_id="r1", entity_id="e1"),)
        c1 = KnowledgeConflict.build("Auth", "module", ConflictType.DUPLICATE, sources)
        c2 = KnowledgeConflict.build("Auth", "module", ConflictType.DUPLICATE, sources)
        assert c1.identity == c2.identity


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeFederationEngine — live RepositoryMemory federation
# ══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeFederationEngine:
    def test_federate_empty(self):
        engine = KnowledgeFederationEngine()
        result = engine.federate({}, organization_id="acme")
        assert isinstance(result, KnowledgeFederationResult)
        assert result.entities_found == 0

    def test_federate_single_repo(self):
        mem = _make_repo_memory("repo-1", [("module", "AuthService"), ("module", "Logger")])
        engine = KnowledgeFederationEngine()
        result = engine.federate({"repo-1": mem}, "acme")
        assert result.entities_found == 2
        assert result.sources_count == 1

    def test_federate_two_repos_shared_entity(self):
        """AuthService in both repos → single OrganizationEntity with 2 sources."""
        mem1 = _make_repo_memory("repo-1", [("module", "AuthService")])
        mem2 = _make_repo_memory("repo-2", [("module", "AuthService")])
        engine = KnowledgeFederationEngine()
        result = engine.federate({"repo-1": mem1, "repo-2": mem2}, "acme")
        auth_entities = [e for e in result.entities if e.entity_name == "AuthService"]
        assert len(auth_entities) == 1
        assert auth_entities[0].repository_count == 2
        assert auth_entities[0].is_shared

    def test_federate_preserves_provenance(self):
        """Each OrganizationEntity must carry KnowledgeSource per repo."""
        mem1 = _make_repo_memory("repo-1", [("module", "AuthService")])
        mem2 = _make_repo_memory("repo-2", [("module", "AuthService")])
        engine = KnowledgeFederationEngine()
        result = engine.federate({"repo-1": mem1, "repo-2": mem2}, "acme")
        e = [x for x in result.entities if x.entity_name == "AuthService"][0]
        repo_ids = {s.repo_id for s in e.sources}
        assert repo_ids == {"repo-1", "repo-2"}

    def test_resolve_identity_single(self):
        mem = _make_repo_memory("repo-1", [("module", "AuthService")])
        engine = KnowledgeFederationEngine()
        sources = engine.resolve_identity("AuthService", "module", {"repo-1": mem})
        assert len(sources) == 1
        assert sources[0].repo_id == "repo-1"

    def test_resolve_identity_multi_repo(self):
        mem1 = _make_repo_memory("repo-1", [("module", "AuthService")])
        mem2 = _make_repo_memory("repo-2", [("module", "AuthService")])
        mem3 = _make_repo_memory("repo-3", [("module", "Logger")])
        engine = KnowledgeFederationEngine()
        sources = engine.resolve_identity(
            "AuthService", "module",
            {"repo-1": mem1, "repo-2": mem2, "repo-3": mem3}
        )
        assert len(sources) == 2
        assert {s.repo_id for s in sources} == {"repo-1", "repo-2"}

    def test_resolve_identity_missing(self):
        mem = _make_repo_memory("repo-1", [("module", "Logger")])
        engine = KnowledgeFederationEngine()
        sources = engine.resolve_identity("AuthService", "module", {"repo-1": mem})
        assert len(sources) == 0

    def test_detect_conflicts_duplicate(self):
        """Same entity in 3+ repos → DUPLICATE conflict."""
        mems = {f"repo-{i}": _make_repo_memory(f"repo-{i}", [("module", "AuthService")])
                for i in range(4)}
        engine = KnowledgeFederationEngine()
        result = engine.federate(mems, "acme")
        dup_conflicts = [c for c in result.conflicts
                         if c.conflict_type == ConflictType.DUPLICATE.value]
        assert len(dup_conflicts) >= 1

    def test_entity_type_filter(self):
        """entity_types filter limits federation scope."""
        mem = _make_repo_memory("r1", [("module", "Auth"), ("service", "PaySvc")])
        engine = KnowledgeFederationEngine()
        result = engine.federate({"r1": mem}, entity_types=("module",))
        assert all(e.entity_type == "module" for e in result.entities)
        assert result.entities_found == 1

    def test_snapshot(self):
        mem = _make_repo_memory("repo-1", [("module", "Auth"), ("module", "Logger")])
        engine = KnowledgeFederationEngine()
        snap = engine.snapshot({"repo-1": mem}, "acme")
        assert isinstance(snap, OrganizationKnowledgeSnapshot)
        assert snap.total_entities == 2
        assert snap.organization_id == "acme"


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeFederationResult
# ══════════════════════════════════════════════════════════════════════════════

class TestFederationResult:
    def test_inherits_platform_result(self):
        r = KnowledgeFederationResult.build((), (), 0, "acme")
        assert isinstance(r, PlatformResult)

    def test_shared_entities_filter(self):
        mem1 = _make_repo_memory("r1", [("module", "Auth")])
        mem2 = _make_repo_memory("r2", [("module", "Auth")])
        engine = KnowledgeFederationEngine()
        result = engine.federate({"r1": mem1, "r2": mem2}, "acme")
        assert len(result.shared_entities) == 1
        assert result.shared_entities[0].entity_name == "Auth"

    def test_has_conflicts(self):
        r = KnowledgeFederationResult(conflicts=(
            KnowledgeConflict.build("x", "t", ConflictType.DUPLICATE,
                                    (KnowledgeSource(repo_id="r", entity_id="e"),)),
        ))
        assert r.has_conflicts


# ══════════════════════════════════════════════════════════════════════════════
# Fabric public API — GA-8B methods
# ══════════════════════════════════════════════════════════════════════════════

class TestFabricGA8BAPI:
    def _fabric_with_repos(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        from venruk.fabric.descriptor import RepositoryDescriptor
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        mem1 = _make_repo_memory("r1", [("module", "Auth"), ("module", "Logger")])
        mem2 = _make_repo_memory("r2", [("module", "Auth"), ("module", "Retry")])
        f.register_repository(RepositoryDescriptor.build("r1", "Repo 1"))
        f.register_repository(RepositoryDescriptor.build("r2", "Repo 2"))
        f.notify_scan_complete("r1", "scan-1", memory=mem1)
        f.notify_scan_complete("r2", "scan-2", memory=mem2)
        return f

    def test_organization_knowledge_returns_result(self):
        f = self._fabric_with_repos()
        result = f.organization_knowledge()
        assert isinstance(result, KnowledgeFederationResult)
        assert result.entities_found >= 3  # Auth, Logger, Retry

    def test_organization_entities(self):
        f = self._fabric_with_repos()
        entities = f.organization_entities()
        assert len(entities) >= 3

    def test_shared_capabilities(self):
        f = self._fabric_with_repos()
        shared = f.shared_capabilities()
        names = {e.entity_name for e in shared}
        assert "Auth" in names  # in both r1 and r2

    def test_knowledge_summary(self):
        f = self._fabric_with_repos()
        summary = f.knowledge_summary()
        assert "total_entities" in summary
        assert summary["sources_count"] == 2