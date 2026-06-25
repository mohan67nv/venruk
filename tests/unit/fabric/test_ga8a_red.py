"""GA-8A RED — Fabric Foundation characterization tests.

These test the existence and contracts of GA-8A components:
  - RepositoryDescriptor (canonical repo identity)
  - RepositoryRegistry (lifecycle management)
  - OrganizationMemory (federated, implements MemoryProvider)
  - EngineeringIntelligenceFabric (org-scale coordinator)
"""
from __future__ import annotations

import pytest
from datetime import datetime, UTC


# ══════════════════════════════════════════════════════════════════════════════
# R1 — RepositoryDescriptor exists and is frozen
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R1_Descriptor:
    def test_importable(self):
        try:
            from venruk.fabric.descriptor import RepositoryDescriptor
        except ImportError:
            pytest.fail("8A-R1: RepositoryDescriptor not importable")

    def test_frozen(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        assert RepositoryDescriptor.__dataclass_params__.frozen

    def test_carries_all_identity_fields(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        d = RepositoryDescriptor(repo_id="repo-1", display_name="Test Repo")
        assert d.repo_id == "repo-1"
        assert d.display_name == "Test Repo"
        assert hasattr(d, "remote_url")
        assert hasattr(d, "default_branch")
        assert hasattr(d, "owner")
        assert hasattr(d, "domain")
        assert hasattr(d, "criticality")
        assert hasattr(d, "status")
        assert hasattr(d, "languages")
        assert hasattr(d, "tags")
        assert hasattr(d, "last_scan")

    def test_inherits_platform_result(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        from venruk.platform import PlatformResult
        d = RepositoryDescriptor(repo_id="r1", display_name="R1")
        assert isinstance(d, PlatformResult)

    def test_status_enum(self):
        from venruk.fabric.descriptor import RepositoryStatus
        assert RepositoryStatus.ACTIVE.value == "active"
        assert RepositoryStatus.STALE.value == "stale"
        assert RepositoryStatus.ARCHIVED.value == "archived"
        assert RepositoryStatus.REMOVED.value == "removed"


# ══════════════════════════════════════════════════════════════════════════════
# R2 — RepositoryRegistry exists and supports CRUD
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R2_Registry:
    def test_importable(self):
        try:
            from venruk.fabric.registry import RepositoryRegistry
        except ImportError:
            pytest.fail("8A-R2: RepositoryRegistry not importable")

    def test_register_returns_descriptor(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        d = reg.register(RepositoryDescriptor(repo_id="r1", display_name="R1"))
        assert d.repo_id == "r1"

    def test_lookup_by_id(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="R1"))
        found = reg.lookup("r1")
        assert found is not None
        assert found.repo_id == "r1"

    def test_lookup_missing_returns_none(self):
        from venruk.fabric.registry import RepositoryRegistry
        reg = RepositoryRegistry()
        assert reg.lookup("nonexistent") is None

    def test_remove(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="R1"))
        reg.remove("r1")
        assert reg.lookup("r1") is None

    def test_list_all(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="R1"))
        reg.register(RepositoryDescriptor(repo_id="r2", display_name="R2"))
        assert len(reg.list_all()) == 2

    def test_stats(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="R1",
                                            status="active"))
        s = reg.stats()
        assert s["total"] == 1
        assert s["active"] == 1


# ══════════════════════════════════════════════════════════════════════════════
# R3 — OrganizationMemory exists and implements MemoryProvider
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R3_OrgMemory:
    def test_importable(self):
        try:
            from venruk.fabric.organization import OrganizationMemory
        except ImportError:
            pytest.fail("8A-R3: OrganizationMemory not importable")

    def test_implements_memory_provider(self):
        from venruk.fabric.organization import OrganizationMemory
        from venruk.fabric import MemoryProvider
        assert issubclass(OrganizationMemory, MemoryProvider)

    def test_has_registry(self):
        from venruk.fabric.organization import OrganizationMemory
        from venruk.fabric.registry import RepositoryRegistry
        mem = OrganizationMemory("org-1")
        assert isinstance(mem.registry, RepositoryRegistry)

    def test_has_scope(self):
        from venruk.fabric.organization import OrganizationMemory
        from venruk.platform import PlatformScope
        mem = OrganizationMemory("org-1")
        assert mem.scope == PlatformScope.ORGANIZATION

    def test_summary(self):
        from venruk.fabric.organization import OrganizationMemory
        mem = OrganizationMemory("org-1")
        s = mem.summary()
        assert s.total_repositories == 0


# ══════════════════════════════════════════════════════════════════════════════
# R4 — EngineeringIntelligenceFabric exists and coordinates
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R4_Fabric:
    def test_importable(self):
        try:
            from venruk.fabric.fabric import EngineeringIntelligenceFabric
        except ImportError:
            pytest.fail("8A-R4: EngineeringIntelligenceFabric not importable")

    def test_has_register(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        assert hasattr(f, "register_repository")

    def test_has_repositories(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        assert hasattr(f, "repositories")

    def test_has_organization_memory(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        assert hasattr(f, "organization_memory")


# ══════════════════════════════════════════════════════════════════════════════
# R5 — Federation works across repos (search)
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R5_Federation:
    def test_importable(self):
        try:
            from venruk.fabric.federation import federated_search
        except ImportError:
            pytest.fail("8A-R5: federation module not importable")