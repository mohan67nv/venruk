"""TierFeatureGate — static vs adaptive composition and domain availability (2031 Y31)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    StaticModeComposition,
    WorkspaceCompositionStrategy,
)

# ── Workspace composition (how intelligence is presented) ─────────────────────
# Community / Free / Pro / Team → static (fixed widgets per mode)
# Business / Enterprise         → adaptive (intent-aware)
# BYOK does NOT change composition — adaptive is Business/Enterprise only.

class Tier(str, Enum):
    COMMUNITY = "community"
    FREE = "free"
    PRO = "pro"
    TEAM = "team"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"


COMPOSITION_STRATEGY: dict[Tier, str] = {
    Tier.COMMUNITY: "static",
    Tier.FREE: "static",
    Tier.PRO: "static",
    Tier.TEAM: "static",
    Tier.BUSINESS: "adaptive",
    Tier.ENTERPRISE: "adaptive",
}

# ── Platform intelligence domains (what the backend computes) ─────────────────

_BASE_DOMAINS: tuple[str, ...] = ("engineering", "security", "architecture", "delivery")

PLATFORM_INTEL_DOMAINS: dict[Tier, tuple[str, ...]] = {
    Tier.COMMUNITY: _BASE_DOMAINS,
    Tier.FREE: _BASE_DOMAINS,
    Tier.PRO: _BASE_DOMAINS,
    Tier.TEAM: _BASE_DOMAINS + ("organization", "memory"),
    Tier.BUSINESS: _BASE_DOMAINS
    + ("organization", "memory", "conversation", "prediction", "business", "threat"),
    Tier.ENTERPRISE: _BASE_DOMAINS
    + (
        "organization",
        "memory",
        "conversation",
        "prediction",
        "business",
        "threat",
        "repository",
        "quality",
        "ownership",
    ),
}

# Unlocked on ANY tier when BYOK is configured (Venruk bears no AI cost).
BYOK_UNLOCKED_DOMAINS: tuple[str, ...] = (
    "conversation",
    "prediction",
    "business",
    "threat",
    "memory",
)

# Managed AI ops/month — Venruk pays up to this quota; BYOK is unlimited on all tiers.
MANAGED_AI_OPS_MONTHLY: dict[Tier, int] = {
    Tier.COMMUNITY: 0,
    Tier.FREE: 0,
    Tier.PRO: 200,
    Tier.TEAM: 2_000,
    Tier.BUSINESS: 20_000,
    Tier.ENTERPRISE: -1,  # unlimited
}

BYOK_AVAILABLE_TIERS: frozenset[Tier] = frozenset(Tier)


@dataclass(frozen=True)
class TenantConfig:
    tier: Tier = Tier.COMMUNITY
    byok_key_configured: bool = False
    tenant_id: str = "default"


class TierFeatureGate:
    """Routes composition strategy and filters platform intelligence domains per tenant."""

    def get_composition_strategy(self, tenant: TenantConfig) -> WorkspaceCompositionStrategy:
        # BYOK does not affect composition — static vs adaptive is tier-only.
        strategy = COMPOSITION_STRATEGY.get(tenant.tier, "static")
        if strategy == "adaptive":
            return AdaptiveCompositionEngine()
        return StaticModeComposition()

    def get_available_domains(self, tenant: TenantConfig) -> list[str]:
        base = list(PLATFORM_INTEL_DOMAINS.get(tenant.tier, PLATFORM_INTEL_DOMAINS[Tier.FREE]))
        if tenant.byok_key_configured:
            return sorted(set(base) | set(BYOK_UNLOCKED_DOMAINS))
        return base

    def get_managed_ai_ops_quota(self, tenant: TenantConfig) -> int:
        return MANAGED_AI_OPS_MONTHLY.get(tenant.tier, 0)

    def can_use_byok(self, tenant: TenantConfig) -> bool:
        return tenant.tier in BYOK_AVAILABLE_TIERS

    def can_use_managed_ai(self, tenant: TenantConfig) -> bool:
        quota = self.get_managed_ai_ops_quota(tenant)
        return quota != 0 or tenant.byok_key_configured

    def is_adaptive_composition(self, tenant: TenantConfig) -> bool:
        return COMPOSITION_STRATEGY.get(tenant.tier, "static") == "adaptive"
