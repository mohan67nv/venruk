"""Sprint 10+ Gen6 — Capability Packs (ENG-0809), flag-gated: gen6_capability_packs."""
from __future__ import annotations

import pytest

from venruk.enterprise.capability_packs import (
    CapabilityPackError,
    CapabilityPackRuntime,
    reset_capability_pack_runtime,
)
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_capability_pack_runtime()
    reset_eng_capability_registry()
    yield
    reset_capability_pack_runtime()
    reset_eng_capability_registry()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN6_CAPABILITY_PACKS", "true")
    return FeatureFlagsRuntime()


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen6_capability_packs") is False


def test_runtime_disabled_blocks() -> None:
    runtime = CapabilityPackRuntime()
    assert runtime.enabled is False
    with pytest.raises(PermissionError):
        runtime.list_packs()


def test_list_canonical_packs(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    packs = runtime.list_packs()
    ids = {p["pack_id"] for p in packs}
    assert ids == {
        "security-pack",
        "architecture-pack",
        "quality-pack",
        "compliance-pack",
        "enterprise-pack",
    }


def test_entitlement_team_gets_security_pack(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    tenant = TenantConfig(tenant_id="t1", tier=Tier.TEAM)
    ent = runtime.check_entitlement(tenant, "security-pack")
    assert ent["tier_ok"] is True
    assert ent["entitled"] is True


def test_entitlement_pro_blocked_from_enterprise_pack(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    tenant = TenantConfig(tenant_id="t1", tier=Tier.PRO)
    ent = runtime.check_entitlement(tenant, "enterprise-pack")
    assert ent["tier_ok"] is False
    assert ent["entitled"] is False


def test_enabled_eng_ids_union(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    tenant = TenantConfig(tenant_id="t1", tier=Tier.ENTERPRISE)
    ids = runtime.enabled_eng_ids(tenant)
    assert "ENG-0800" in ids
    assert "ENG-0103" in ids
    assert len(ids) == len(set(ids))


def test_resolve_for_tenant_includes_entitlement(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    tenant = TenantConfig(tenant_id="t1", tier=Tier.BUSINESS)
    resolved = runtime.resolve_for_tenant(tenant)
    assert len(resolved) == 5
    assert all("entitlement" in p for p in resolved)


def test_validate_pack_checks_registry(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    report = runtime.validate_pack("quality-pack")
    assert report["valid"] is True
    assert report["eng_count"] == 2
    assert len(report["bound"]) == 2


def test_unknown_pack_raises(_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_enabled)
    with pytest.raises(CapabilityPackError):
        runtime.get_pack("nonexistent-pack")


def test_eng0809_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0809")
    assert rec.module == "venruk.enterprise.capability_packs"
    assert rec.status == "partial"
