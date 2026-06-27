"""GA-7C GREEN — RepositoryCapability / CapabilityIdentity / CapabilityStatus."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC
from venruk.intelligence.capabilities.capability_models import (
    CAPABILITY_VERSION, RepositoryCapability, CapabilityIdentity, CapabilityStatus,
)


class TestCapabilityIdentity:
    def test_frozen(self):
        ident = CapabilityIdentity.build("JWT Authentication", category="authentication")
        with pytest.raises(AttributeError):
            ident.canonical_name = "changed"

    def test_canonical_id_is_logical_id(self):
        ident = CapabilityIdentity.build("Auth")
        assert ident.canonical_id == ident.logical_id

    def test_deterministic_build(self):
        a = CapabilityIdentity.build("Auth", category="authentication", tags=("jwt",))
        b = CapabilityIdentity.build("Auth", category="authentication", tags=("jwt",))
        assert a.logical_id == b.logical_id
        assert a.semantic_id == b.semantic_id

    def test_canonical_name_stored(self):
        ident = CapabilityIdentity.build("Payment Gateway")
        assert ident.canonical_name == "Payment Gateway"

    def test_normalized_name(self):
        ident = CapabilityIdentity.build("JWT Authentication Service")
        assert " " not in ident.normalized_name
        assert ident.normalized_name.islower()


class TestRepositoryCapability:
    def test_frozen(self):
        cap = RepositoryCapability.build("AuthService", category="authentication")
        with pytest.raises(AttributeError):
            cap.confidence = 0.5

    def test_build_assigns_deterministic_id(self):
        a = RepositoryCapability.build("Auth", category="authentication")
        b = RepositoryCapability.build("Auth", category="authentication")
        assert a.capability_id == b.capability_id

    def test_active_by_default(self):
        cap = RepositoryCapability.build("Auth")
        assert cap.is_active
        assert cap.status == CapabilityStatus.ACTIVE

    def test_is_deprecated(self):
        cap = RepositoryCapability.build("Auth", status=CapabilityStatus.DEPRECATED)
        assert cap.is_deprecated

    def test_is_persistent(self):
        cap = RepositoryCapability.build("Auth")
        assert not cap.is_persistent
        cap2 = cap.updated("s2", datetime.now(UTC))
        assert cap2.is_persistent

    def test_updated_preserves_first_seen(self):
        t1 = datetime.now(UTC)
        cap = RepositoryCapability.build("Auth", scan_id="s1", scan_time=t1)
        cap2 = cap.updated("s2", datetime.now(UTC))
        assert cap2.first_seen_scan == "s1"
        assert cap2.scan_count == 2

    def test_updated_merges_consumers(self):
        cap = RepositoryCapability.build("Auth", consumers=("mod1",))
        cap2 = cap.updated("s2", datetime.now(UTC), consumers=("mod2",))
        assert "mod1" in cap2.consumers
        assert "mod2" in cap2.consumers

    def test_confidence_range(self):
        cap = RepositoryCapability.build("Auth", confidence=0.5)
        assert 0.0 <= cap.confidence <= 1.0

    def test_consumer_count(self):
        cap = RepositoryCapability.build("Auth", consumers=("a", "b", "c"))
        assert cap.consumer_count == 3


class TestCapabilityStatus:
    def test_enum_values(self):
        assert CapabilityStatus.ACTIVE.value == "active"
        assert CapabilityStatus.DEPRECATED.value == "deprecated"
        assert CapabilityStatus.REMOVED.value == "removed"
