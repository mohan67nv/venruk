"""GA-8A.1 RED — Stabilization contract tests.

These tests define exactly what the stabilized GA-8A API should look like.
They fail until the stabilization is complete.
"""
from __future__ import annotations

import pytest
from venruk.platform import PlatformResult, PlatformScope


# ══════════════════════════════════════════════════════════════════════════════
# R1: RepositoryDescriptor extended lifecycle fields
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_S1_DescriptorEnhancement:
    def test_descriptor_has_repo_type(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert hasattr(d, "repo_type")

    def test_descriptor_has_maturity(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert hasattr(d, "maturity")

    def test_descriptor_has_compliance_profile(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert hasattr(d, "compliance_profile")

    def test_descriptor_has_deployment_env(self):
        from venruk.fabric.descriptor import RepositoryDescriptor
        d = RepositoryDescriptor(repo_id="r1", display_name="T")
        assert hasattr(d, "deployment_env")


# ══════════════════════════════════════════════════════════════════════════════
# R2: RepositoryStatus extended lifecycle states
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_S2_LifecycleStates:
    def test_status_registering(self):
        from venruk.fabric.descriptor import RepositoryStatus
        assert RepositoryStatus.REGISTERING.value == "registering"

    def test_status_failed(self):
        from venruk.fabric.descriptor import RepositoryStatus
        assert RepositoryStatus.FAILED.value == "failed"

    def test_status_unknown(self):
        from venruk.fabric.descriptor import RepositoryStatus
        assert RepositoryStatus.UNKNOWN.value == "unknown"


# ══════════════════════════════════════════════════════════════════════════════
# R3: RepositoryRegistry canonical API (no duplicate names)
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_S3_RegistryCanonical:
    def test_canonical_statistics_method(self):
        from venruk.fabric.registry import RepositoryRegistry
        reg = RepositoryRegistry()
        s = reg.statistics()
        assert "total_repos" in s

    def test_canonical_all_repositories_method(self):
        from venruk.fabric.registry import RepositoryRegistry
        assert RepositoryRegistry().all_repositories() == ()

    def test_repositories_by_status(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="A", status="active"))
        reg.register(RepositoryDescriptor(repo_id="r2", display_name="B", status="stale"))
        assert len(reg.repositories_by_status("active")) == 1
        assert len(reg.repositories_by_status("stale")) == 1

    def test_archived_repositories(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="A", status="archived"))
        assert len(reg.archived_repositories()) == 1

    def test_find_by_criticality(self):
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        reg = RepositoryRegistry()
        reg.register(RepositoryDescriptor(repo_id="r1", display_name="Critical", criticality="critical"))
        reg.register(RepositoryDescriptor(repo_id="r2", display_name="Low", criticality="low"))
        assert len(reg.find_by_criticality("critical")) == 1

    def test_o1_lookup_performance(self):
        """Registry lookup must be O(1) regardless of size."""
        from venruk.fabric.registry import RepositoryRegistry
        from venruk.fabric.descriptor import RepositoryDescriptor
        import time
        reg = RepositoryRegistry()
        for i in range(500):
            reg.register(RepositoryDescriptor(repo_id=f"repo-{i}", display_name=f"R{i}"))
        t0 = time.monotonic()
        for _ in range(1000):
            reg.lookup("repo-250")
        elapsed = (time.monotonic() - t0) * 1000
        assert elapsed < 200, f"Lookup over 1000 calls: {elapsed:.1f}ms — should be < 200ms"


# ══════════════════════════════════════════════════════════════════════════════
# R4: Single canonical OrganizationMemory
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_S4_SingleOrgMemory:
    def test_canonical_import(self):
        """OrganizationMemory must be importable from one canonical location."""
        try:
            from venruk.fabric.organization import OrganizationMemory
        except ImportError:
            pytest.fail("OrganizationMemory not importable from venruk.fabric.organization")

    def test_has_ingest_scan(self):
        from venruk.fabric.organization import OrganizationMemory
        mem = OrganizationMemory("org-1")
        assert hasattr(mem, "ingest_scan")

    def test_has_register_repository_with_descriptor(self):
        from venruk.fabric.organization import OrganizationMemory
        from venruk.fabric.descriptor import RepositoryDescriptor
        mem = OrganizationMemory("org-1")
        # register_repository should accept a RepositoryDescriptor
        desc = RepositoryDescriptor(repo_id="r1", display_name="Svc A")
        result = mem.register_repository(desc)
        assert result.repo_id == "r1"

    def test_has_repository_ids(self):
        from venruk.fabric.organization import OrganizationMemory
        mem = OrganizationMemory("org-1")
        assert hasattr(mem, "repository_ids")

    def test_organization_id_property(self):
        from venruk.fabric.organization import OrganizationMemory
        mem = OrganizationMemory("acme-org")
        assert mem.organization_id == "acme-org"


# ══════════════════════════════════════════════════════════════════════════════
# R5: Fabric clean API
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_S5_FabricCleanAPI:
    def test_has_notify_scan_complete(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        assert hasattr(f, "notify_scan_complete")

    def test_has_stale_repositories(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        assert hasattr(f, "stale_repositories")

    def test_repositories_returns_tuple(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="org-1"))
        result = f.repositories()
        assert isinstance(result, tuple)