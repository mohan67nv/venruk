"""GA-7B GREEN — StableEntityIdentity contract tests."""
from __future__ import annotations
import pytest
from venruk.intelligence.memory.identity import StableEntityIdentity, _normalize, IDENTITY_VERSION


class TestNormalize:
    def test_camel_case(self):
        assert "authentication_service" in _normalize("AuthenticationService")

    def test_snake_case(self):
        assert _normalize("jwt_auth") == "jwt_auth"

    def test_mixed(self):
        assert _normalize("JwtAuthService") != ""


class TestStableEntityIdentityBuild:
    def test_build_returns_frozen(self):
        identity = StableEntityIdentity.build("module", "AuthService", repo_id="repo-1")
        with pytest.raises((AttributeError, TypeError)):
            identity.entity_type = "changed"

    def test_ids_are_deterministic(self):
        a = StableEntityIdentity.build("module", "AuthService", repo_id="repo-1")
        b = StableEntityIdentity.build("module", "AuthService", repo_id="repo-1")
        assert a.physical_id == b.physical_id
        assert a.logical_id == b.logical_id
        assert a.semantic_id == b.semantic_id

    def test_logical_id_independent_of_repo_id(self):
        a = StableEntityIdentity.build("module", "AuthService", repo_id="repo-1")
        b = StableEntityIdentity.build("module", "AuthService", repo_id="repo-2")
        assert a.logical_id == b.logical_id

    def test_physical_id_differs_by_repo(self):
        a = StableEntityIdentity.build("module", "AuthService", repo_id="repo-1", file_path="src/auth.py")
        b = StableEntityIdentity.build("module", "AuthService", repo_id="repo-2", file_path="src/auth.py")
        assert a.physical_id != b.physical_id

    def test_three_ids_are_distinct(self):
        identity = StableEntityIdentity.build(
            "module", "AuthService", repo_id="repo-1", file_path="src/auth.py",
            capability_tags=("jwt", "authentication")
        )
        assert identity.physical_id != identity.logical_id
        assert identity.logical_id != identity.semantic_id
        assert identity.physical_id != identity.semantic_id

    def test_canonical_id_equals_logical_id(self):
        identity = StableEntityIdentity.build("service", "PaymentGateway")
        assert identity.canonical_id == identity.logical_id

    def test_logical_id_stable_across_file_moves(self):
        a = StableEntityIdentity.build("module", "AuthService", repo_id="r", file_path="old/auth.py")
        b = StableEntityIdentity.build("module", "AuthService", repo_id="r", file_path="new/auth.py")
        assert a.logical_id == b.logical_id

    def test_semantic_id_stable_with_same_capabilities(self):
        a = StableEntityIdentity.build("module", "AuthService", capability_tags=("jwt", "token"))
        b = StableEntityIdentity.build("module", "JwtAuthService", capability_tags=("jwt", "token"))
        assert a.semantic_id == b.semantic_id

    def test_normalized_name(self):
        identity = StableEntityIdentity.build("module", "JwtAuthenticationService")
        assert identity.normalized_name.replace("_", "").islower()

    def test_identity_version(self):
        identity = StableEntityIdentity.build("module", "Auth")
        assert identity.identity_version == IDENTITY_VERSION

    def test_from_knowledge_entity(self):
        from venruk.intelligence.knowledge.entity import KnowledgeEntity
        from venruk.intelligence.knowledge.models import KnowledgeEntityType
        entity = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "AuthService", "cap-1")
        identity = StableEntityIdentity.from_knowledge_entity(entity, repo_id="repo-x")
        assert identity.entity_type == "module"
        assert identity.entity_name == "AuthService"

    def test_with_file_path_preserves_logical_id(self):
        a = StableEntityIdentity.build("module", "Auth")
        b = a.with_file_path("new/path.py")
        assert a.logical_id == b.logical_id
        assert b.file_path == "new/path.py"

    def test_is_path_stable_with_path(self):
        identity = StableEntityIdentity.build("module", "Auth", file_path="src/auth.py")
        assert identity.is_path_stable

    def test_is_path_stable_without_path(self):
        identity = StableEntityIdentity.build("module", "Auth")
        assert not identity.is_path_stable
