"""GA-7.3 RED+GREEN — PlatformScope, MemoryProvider, Generation 2 skeleton tests."""
from __future__ import annotations

import pytest
from venruk.platform import generate_id, PlatformScope, PlatformResult
from venruk.fabric import (
    MemoryProvider,
    OrganizationMemoryConfig,
    OrganizationMemorySummary,
    OrganizationIdentity,
    CrossRepositoryQuery,
    FabricConfig,
    EngineeringIntelligenceFabric,
)


# ══════════════════════════════════════════════════════════════════════════════
# PlatformScope
# ══════════════════════════════════════════════════════════════════════════════

class TestPlatformScope:
    def test_scope_values(self):
        assert PlatformScope.REPOSITORY.value == "repository"
        assert PlatformScope.ORGANIZATION.value == "organization"
        assert PlatformScope.GLOBAL.value == "global"

    def test_scope_is_string_enum(self):
        assert isinstance(PlatformScope.REPOSITORY, str)

    def test_scope_backward_compat(self):
        """No scope = backward compatible with pre-7.3 IDs."""
        old = generate_id("ent", "module", "AuthService")
        new = generate_id("ent", "module", "AuthService", scope="")
        assert old == new

    def test_scope_produces_different_ids_per_repo(self):
        r1 = generate_id("ent", "module", "AuthService", scope="repo-1")
        r2 = generate_id("ent", "module", "AuthService", scope="repo-2")
        assert r1 != r2

    def test_scope_via_enum(self):
        id_val = generate_id("ent", "AuthService", scope=PlatformScope.REPOSITORY)
        assert id_val.startswith("ent.")

    def test_all_scope_values(self):
        for s in PlatformScope:
            id_val = generate_id("test", "x", scope=s)
            assert id_val.startswith("test.")

    def test_id_deterministic_with_scope(self):
        """Same scope + inputs = same ID."""
        id1 = generate_id("ent", "AuthService", scope="repo-42")
        id2 = generate_id("ent", "AuthService", scope="repo-42")
        assert id1 == id2


# ══════════════════════════════════════════════════════════════════════════════
# MemoryProvider
# ══════════════════════════════════════════════════════════════════════════════

class TestMemoryProvider:
    def test_memory_provider_is_abc(self):
        assert hasattr(MemoryProvider, "__abstractmethods__")

    def test_memory_provider_required_methods(self):
        methods = ["entity", "all_entities", "entity_history", "summary",
                   "node_count", "edge_count"]
        for m in methods:
            assert hasattr(MemoryProvider, m)

    def test_memory_provider_has_scope(self):
        assert "scope" in dir(MemoryProvider)
        assert "identity" in dir(MemoryProvider)

    def test_cannot_instantiate(self):
        with pytest.raises(TypeError):
            MemoryProvider()


# ══════════════════════════════════════════════════════════════════════════════
# Organization Identity
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationIdentity:
    def test_build(self):
        oid = OrganizationIdentity.build(
            "module", "AuthService",
            repository_ids=("repo-1", "repo-2"),
            primary_repo="repo-1",
        )
        assert oid.entity_type == "module"
        assert oid.repository_ids == ("repo-1", "repo-2")

    def test_identity_is_deterministic(self):
        oid1 = OrganizationIdentity.build("module", "AuthService", scope="test-org")
        oid2 = OrganizationIdentity.build("module", "AuthService", scope="test-org")
        assert oid1.identity == oid2.identity

    def test_inherits_platform_result(self):
        oid = OrganizationIdentity.build("module", "AuthService")
        assert isinstance(oid, PlatformResult)


# ══════════════════════════════════════════════════════════════════════════════
# Generation 2 skeleton
# ══════════════════════════════════════════════════════════════════════════════

class TestGeneration2Skeleton:
    def test_org_memory_summary_inherits_platform_result(self):
        s = OrganizationMemorySummary(total_repositories=5)
        assert isinstance(s, PlatformResult)

    def test_org_memory_summary_is_empty(self):
        s = OrganizationMemorySummary()
        assert s.is_empty

    def test_org_memory_summary_not_empty(self):
        s = OrganizationMemorySummary(total_repositories=5)
        assert not s.is_empty

    def test_cross_repo_query_inherits_platform_result(self):
        q = CrossRepositoryQuery(query_type="capability", target_id="x")
        assert isinstance(q, PlatformResult)

    def test_fabric_config(self):
        config = FabricConfig(
            organization_id="org-1",
            repository_ids=("repo-1", "repo-2"),
        )
        assert config.organization_id == "org-1"

    def test_fabric_can_instantiate(self):
        fabric = EngineeringIntelligenceFabric(
            FabricConfig(organization_id="org-1")
        )
        assert fabric.scope == PlatformScope.ORGANIZATION

    def test_org_memory_config(self):
        config = OrganizationMemoryConfig(
            organization_id="org-1",
            repository_ids=("repo-1", "repo-2"),
            federation_strategy="lazy",
        )
        assert config.federation_strategy == "lazy"


# ══════════════════════════════════════════════════════════════════════════════
# Existing tests must still pass — backward compatibility
# ══════════════════════════════════════════════════════════════════════════════

class TestBackwardCompatibility:
    def test_existing_generate_id_still_works(self):
        """Pre-7.3 code must still produce identical IDs."""
        # These are the IDs used by all existing engines
        id_val = generate_id("ent", "module", "Service")
        assert id_val.startswith("ent.")
        # Calling without scope is backward compatible
        id_val2 = generate_id("ent", "module", "Service", scope="")
        assert id_val == id_val2

    def test_existing_platform_core_unchanged(self):
        from venruk.platform import (
            PlatformArtifact, PlatformResult, PlatformMetrics,
            PlatformDiagnostics, PlatformVersion, PlatformTimer,
        )
        assert PlatformResult.__dataclass_params__.frozen