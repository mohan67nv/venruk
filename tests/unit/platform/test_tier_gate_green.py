"""TierFeatureGate — composition routing and BYOK domain unlocks."""
from __future__ import annotations

import pytest

from venruk.platform.composition import AdaptiveCompositionEngine, StaticModeComposition
from venruk.platform.tier_gate import (
    BYOK_UNLOCKED_DOMAINS,
    MANAGED_AI_OPS_MONTHLY,
    PLATFORM_INTEL_DOMAINS,
    TenantConfig,
    Tier,
    TierFeatureGate,
)


@pytest.fixture
def gate() -> TierFeatureGate:
    return TierFeatureGate()


def test_static_tiers_use_static_composition(gate: TierFeatureGate) -> None:
    for tier in (Tier.COMMUNITY, Tier.FREE):
        tenant = TenantConfig(tier=tier)
        strategy = gate.get_composition_strategy(tenant)
        assert isinstance(strategy, StaticModeComposition)


def test_pro_uses_adaptive_composition(gate: TierFeatureGate) -> None:
    tenant = TenantConfig(tier=Tier.PRO)
    assert isinstance(gate.get_composition_strategy(tenant), AdaptiveCompositionEngine)


def test_adaptive_tiers_use_adaptive_composition(gate: TierFeatureGate) -> None:
    for tier in (Tier.PRO, Tier.BUSINESS, Tier.ENTERPRISE):
        tenant = TenantConfig(tier=tier)
        strategy = gate.get_composition_strategy(tenant)
        assert isinstance(strategy, AdaptiveCompositionEngine)


def test_byok_does_not_change_composition_strategy(gate: TierFeatureGate) -> None:
    community_byok = TenantConfig(tier=Tier.COMMUNITY, byok_key_configured=True)
    assert isinstance(gate.get_composition_strategy(community_byok), StaticModeComposition)

    business_byok = TenantConfig(tier=Tier.BUSINESS, byok_key_configured=True)
    assert isinstance(gate.get_composition_strategy(business_byok), AdaptiveCompositionEngine)


def test_base_domains_all_tiers_without_byok(gate: TierFeatureGate) -> None:
    for tier in Tier:
        domains = gate.get_available_domains(TenantConfig(tier=tier))
        assert set(PLATFORM_INTEL_DOMAINS[tier]).issubset(set(domains))
        if tier in (Tier.COMMUNITY, Tier.FREE, Tier.PRO):
            assert "organization" not in domains
            assert "memory" not in domains


def test_team_tier_includes_organization_and_memory(gate: TierFeatureGate) -> None:
    domains = gate.get_available_domains(TenantConfig(tier=Tier.TEAM))
    assert "organization" in domains
    assert "memory" in domains
    assert "conversation" not in domains


def test_enterprise_tier_includes_full_domain_set(gate: TierFeatureGate) -> None:
    domains = gate.get_available_domains(TenantConfig(tier=Tier.ENTERPRISE))
    assert "repository" in domains
    assert "quality" in domains
    assert "ownership" in domains


def test_byok_unlocks_ai_domains_on_any_tier(gate: TierFeatureGate) -> None:
    tenant = TenantConfig(tier=Tier.PRO, byok_key_configured=True)
    domains = set(gate.get_available_domains(tenant))
    for domain in BYOK_UNLOCKED_DOMAINS:
        assert domain in domains
    assert "organization" not in domains
    assert "repository" not in domains


def test_byok_on_community_self_hosted_still_static_composition(gate: TierFeatureGate) -> None:
    tenant = TenantConfig(tier=Tier.COMMUNITY, byok_key_configured=True)
    assert gate.is_adaptive_composition(tenant) is False
    domains = set(gate.get_available_domains(tenant))
    assert domains >= set(BYOK_UNLOCKED_DOMAINS)
    assert "organization" not in domains


def test_byok_union_does_not_duplicate_domains(gate: TierFeatureGate) -> None:
    team_byok = TenantConfig(tier=Tier.TEAM, byok_key_configured=True)
    domains = gate.get_available_domains(team_byok)
    assert domains.count("memory") == 1
    assert "conversation" in domains
    assert "prediction" in domains


def test_managed_ai_ops_quotas() -> None:
    assert MANAGED_AI_OPS_MONTHLY[Tier.COMMUNITY] == 150
    assert MANAGED_AI_OPS_MONTHLY[Tier.FREE] == 150
    assert MANAGED_AI_OPS_MONTHLY[Tier.PRO] == 1000
    assert MANAGED_AI_OPS_MONTHLY[Tier.ENTERPRISE] == -1


def test_can_use_managed_ai_on_free_tier(gate: TierFeatureGate) -> None:
    free = TenantConfig(tier=Tier.FREE, byok_key_configured=False)
    assert gate.can_use_managed_ai(free) is True


def test_can_use_managed_ai_with_byok_on_free_tier(gate: TierFeatureGate) -> None:
    free_byok = TenantConfig(tier=Tier.FREE, byok_key_configured=True)
    assert gate.can_use_managed_ai(free_byok) is True
