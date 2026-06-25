"""GA-8A GREEN — Fabric Foundation contract tests."""
from __future__ import annotations

import pytest
from datetime import datetime, UTC
from venruk.platform import PlatformResult, PlatformScope, PlatformVersion, PlatformProvenance
from venruk.fabric import MemoryProvider, FabricConfig
from venruk.fabric.registry import RepositoryDescriptor, RepositoryRegistry
from venruk.fabric.organization import OrganizationMemory
from venruk.fabric import OrganizationMemorySummary
from venruk.fabric.fabric import EngineeringIntelligenceFabric


class TestDescriptor:
    def test_fingerprint_deterministic(self):
        d1 = RepositoryDescriptor(repo_id="r1", display_name="T", repo_path="/a")
        d2 = RepositoryDescriptor(repo_id="r1", display_name="T", repo_path="/a")
        assert d1.fingerprint == d2.fingerprint

    def test_fingerprint_different_for_different_paths(self):
        d1 = RepositoryDescriptor(repo_id="r1", display_name="T", repo_path="/a")
        d2 = RepositoryDescriptor(repo_id="r1", display_name="T", repo_path="/b")
        assert d1.fingerprint != d2.fingerprint

    def test_default_status_active(self):
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert d.status == "registering"  # Default is REGISTERING per lifecycle design

    def test_trust_metadata_present(self):
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert isinstance(d.version, PlatformVersion)
        assert isinstance(d.provenance, PlatformProvenance)

    def test_immutable(self):
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        with pytest.raises(Exception):
            d.repo_id = "changed"


class TestRegistry:
    def test_lookup_missing_returns_none(self):
        reg = RepositoryRegistry()
        assert reg.lookup("nonexistent") is None

    def test_statistics_empty(self):
        reg = RepositoryRegistry()
        assert reg.statistics()["total_repos"] == 0

    def test_statistics_with_mixed_status(self):
        reg = RepositoryRegistry()
        from dataclasses import replace
        active = RepositoryDescriptor(repo_id="r1", display_name="A", status="active")
        stale = RepositoryDescriptor(repo_id="r2", display_name="S", status="stale")
        reg.register(active)
        reg.register(stale)
        s = reg.statistics()
        assert s["total_repos"] == 2
        assert s["active"] == 1
        assert s["stale"] == 1

    def test_update_preserves(self):
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="Old"))
        reg.update(RepositoryDescriptor(repo_id="r1", display_name="New", tags=("python",)))
        assert reg.lookup("r1").display_name == "New"
        assert len(reg.lookup_by_tag("python")) == 1

    def test_all_repositories_empty(self):
        assert RepositoryRegistry().all_repositories() == ()


class TestOrgMemory:
    def test_summary(self):
        mem = OrganizationMemory("acme")
        s = mem.summary()
        assert s.organization_id == "acme"
        assert s.is_empty

    def test_register_multiple_repos(self):
        from venruk.intelligence.memory.memory import RepositoryMemory
        from venruk.intelligence.memory.store import InMemoryStore
        mem = OrganizationMemory("acme")
        mem.register_repository("r1", RepositoryMemory("r1", InMemoryStore()))
        mem.register_repository("r2", RepositoryMemory("r2", InMemoryStore()))
        assert mem.node_count() == 0  # empty repos, no entities
        assert len(mem.repository_ids()) == 2

    def test_scope_is_organization(self):
        mem = OrganizationMemory("acme")
        assert mem.scope == PlatformScope.ORGANIZATION

    def test_implements_memory_provider(self):
        assert issubclass(OrganizationMemory, MemoryProvider)


class TestFabric:
    def test_fabric_create(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        assert f.scope == PlatformScope.ORGANIZATION

    def test_fabric_register_and_summary(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        f.register_repository(RepositoryDescriptor(repo_id="r1", display_name="Svc A"))
        s = f.summary()
        assert s["total_repositories"] == 1

    def test_fabric_remove(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        f.register_repository(RepositoryDescriptor(repo_id="r1", display_name="Svc"))
        f.remove_repository("r1")
        assert f.registry.lookup("r1") is None

    def test_fabric_search_skeleton(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        result = f.search("auth")
        assert result["federated"] is True

    def test_fabric_diagnostics(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        d = f.diagnostics()
        assert d["healthy"] is True


class TestFederationPrinciple:
    """Verify the federation principle: no centralization, no global graph."""

    def test_registry_owns_descriptors_not_memory(self):
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="T"))
        # Registry has NO reference to RepositoryMemory
        assert not hasattr(reg, "_repo_memories")

    def test_org_memory_coordinates_not_duplicates(self):
        from venruk.intelligence.memory.memory import RepositoryMemory
        from venruk.intelligence.memory.store import InMemoryStore
        mem = OrganizationMemory("acme")
        rm = RepositoryMemory("r1", InMemoryStore())
        mem.register_repository("r1", rm)
        # OrganizationMemory wraps, doesn't copy
        assert mem.repository_memories()["r1"] is rm

    def test_fabric_delegates_to_registry(self):
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        f.register_repository(RepositoryDescriptor(repo_id="r1", display_name="Svc"))
        # Fabric delegates to registry
        assert f.registry.lookup("r1").repo_id == "r1"