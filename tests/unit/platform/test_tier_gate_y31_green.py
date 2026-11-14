"""Y31 — TierFeatureGate routing: static vs adaptive composition path."""
from __future__ import annotations

import pytest

from venruk.platform.tier_gate import (
    BYOK_UNLOCKED_DOMAINS,
    COMPOSITION_STRATEGY,
    MANAGED_AI_OPS_MONTHLY,
    PLATFORM_INTEL_DOMAINS,
    TenantConfig,
    Tier,
    TierFeatureGate,
)
from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    StaticModeComposition,
)


# ── Tier table tests ──────────────────────────────────────────────────────────

def test_all_tiers_have_composition_strategy() -> None:
    for tier in Tier:
        assert tier in COMPOSITION_STRATEGY, f"Missing composition strategy for {tier}"


def test_static_tiers() -> None:
    for tier in (Tier.COMMUNITY, Tier.FREE):
        assert COMPOSITION_STRATEGY[tier] == "static", f"{tier} should be static"


def test_team_is_adaptive() -> None:
    assert COMPOSITION_STRATEGY[Tier.TEAM] == "adaptive"


def test_pro_is_adaptive() -> None:
    assert COMPOSITION_STRATEGY[Tier.PRO] == "adaptive"


def test_adaptive_tiers() -> None:
    for tier in (Tier.PRO, Tier.BUSINESS, Tier.ENTERPRISE):
        assert COMPOSITION_STRATEGY[tier] == "adaptive", f"{tier} should be adaptive"


def test_all_tiers_have_domains() -> None:
    base = {"engineering", "security", "architecture", "delivery"}
    for tier in Tier:
        domains = set(PLATFORM_INTEL_DOMAINS[tier])
        assert base <= domains, f"{tier} missing base domains"


def test_enterprise_has_superset_of_business_domains() -> None:
    biz = set(PLATFORM_INTEL_DOMAINS[Tier.BUSINESS])
    ent = set(PLATFORM_INTEL_DOMAINS[Tier.ENTERPRISE])
    assert biz <= ent, "Enterprise must include all Business domains"


def test_managed_ai_ops_unlimited_for_enterprise() -> None:
    assert MANAGED_AI_OPS_MONTHLY[Tier.ENTERPRISE] == -1  # unlimited sentinel


def test_byok_available_on_all_tiers() -> None:
    gate = TierFeatureGate()
    for tier in Tier:
        config = TenantConfig(tier=tier)
        assert gate.can_use_byok(config)


# ── TierFeatureGate composition routing ──────────────────────────────────────

def test_community_gets_static_composition() -> None:
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.COMMUNITY)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, StaticModeComposition)


def test_team_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.TEAM)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, AdaptiveCompositionEngine)


def test_business_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.BUSINESS)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, AdaptiveCompositionEngine)


def test_enterprise_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.ENTERPRISE)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, AdaptiveCompositionEngine)


def test_pro_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.PRO)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, AdaptiveCompositionEngine)


def test_is_adaptive_composition_flag() -> None:
    gate = TierFeatureGate()
    assert not gate.is_adaptive_composition(TenantConfig(tier=Tier.FREE))
    assert gate.is_adaptive_composition(TenantConfig(tier=Tier.PRO))
    assert gate.is_adaptive_composition(TenantConfig(tier=Tier.BUSINESS))
    assert gate.is_adaptive_composition(TenantConfig(tier=Tier.ENTERPRISE))


# ── BYOK domain unlock ────────────────────────────────────────────────────────

def test_byok_unlocks_ai_domains_on_community() -> None:
    gate = TierFeatureGate()
    without = set(gate.get_available_domains(TenantConfig(tier=Tier.COMMUNITY, byok_key_configured=False)))
    with_byok = set(gate.get_available_domains(TenantConfig(tier=Tier.COMMUNITY, byok_key_configured=True)))
    assert with_byok > without
    assert "conversation" in with_byok
    assert "prediction" in with_byok


def test_byok_does_not_change_composition_strategy() -> None:
    """BYOK unlocks AI domains but does NOT flip Community to adaptive composition."""
    gate = TierFeatureGate()
    config = TenantConfig(tier=Tier.COMMUNITY, byok_key_configured=True)
    assert not gate.is_adaptive_composition(config)
    strategy = gate.get_composition_strategy(config)
    assert isinstance(strategy, StaticModeComposition)


# ── FaceService integration ───────────────────────────────────────────────────

def test_face_service_routes_community_to_static(tmp_path) -> None:
    from venruk.workspace import create_workspace
    from venruk.app.face_service import FaceService
    from venruk.projections.models import ViewKind

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    svc = FaceService()
    view, cache_hit = svc.render_view_with_cache_status(
        ws,
        ViewKind.ENGINEERING,
        use_cache=False,
        tenant_config=TenantConfig(tier=Tier.COMMUNITY),
    )
    assert "widgets" in view or "kind" in view
    assert cache_hit is False


def test_face_service_routes_business_to_adaptive_same_output(tmp_path) -> None:
    """Business tier → AdaptiveCompositionEngine; output contract identical to static."""
    from venruk.workspace import create_workspace
    from venruk.app.face_service import FaceService
    from venruk.projections.models import ViewKind

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    svc = FaceService()

    static_view, _ = svc.render_view_with_cache_status(
        ws,
        ViewKind.ENGINEERING,
        use_cache=False,
        tenant_config=TenantConfig(tier=Tier.COMMUNITY),
    )
    adaptive_view, _ = svc.render_view_with_cache_status(
        ws,
        ViewKind.ENGINEERING,
        use_cache=False,
        tenant_config=TenantConfig(tier=Tier.BUSINESS),
    )
    # Both return the same contract — adaptive delegates to static until Y33.
    assert set(static_view.keys()) == set(adaptive_view.keys())


def test_y31_gate_business_tier_enables_adaptive(tmp_path) -> None:
    """Gate: Business tier → adaptive composition path is resolved."""
    gate = TierFeatureGate()
    biz = TenantConfig(tier=Tier.BUSINESS)
    assert gate.is_adaptive_composition(biz)
    assert isinstance(gate.get_composition_strategy(biz), AdaptiveCompositionEngine)
    domains = gate.get_available_domains(biz)
    for d in ("engineering", "security", "memory", "prediction", "threat"):
        assert d in domains, f"Business tier missing domain: {d}"
