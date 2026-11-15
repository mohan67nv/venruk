"""TierFeatureGate — static vs adaptive composition and domain availability (2031 Y31)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    StaticModeComposition,
    WorkspaceCompositionStrategy,
)
from venruk.platform.entitlements import (
    EntitlementError,
    adaptive_composition_tiers_from_manifest,
    assert_feature_allowed,
    managed_ai_ops_from_manifest,
)

# ── Workspace composition (how intelligence is presented) ─────────────────────
# Free / community → static. Pro+ → adaptive (entitlements_manifest.json).
# BYOK does NOT change composition — adaptive is tier-only.


class Tier(str, Enum):
    COMMUNITY = "community"
    FREE = "free"
    PRO = "pro"
    TEAM = "team"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"


def _build_composition_strategy() -> dict[Tier, str]:
    adaptive = adaptive_composition_tiers_from_manifest()
    return {tier: ("adaptive" if tier.value in adaptive else "static") for tier in Tier}


COMPOSITION_STRATEGY: dict[Tier, str] = _build_composition_strategy()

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

# Managed AI ops/month — sourced from entitlements_manifest.json (Free = 150 Ask/mo).
_ops_by_name = managed_ai_ops_from_manifest()
MANAGED_AI_OPS_MONTHLY: dict[Tier, int] = {tier: _ops_by_name.get(tier.value, 0) for tier in Tier}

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


METERED_JOB_ENTITLEMENTS: dict[str, str] = {
    "fleet.scan": "execution",
    "workspace.build": "execution",
    "learning.snapshot": "knowledge_publishing",
}


class MeteredEntitlementGuard:
    """Enforce manifest entitlements before recording metered jobs (P-06 H-10)."""

    def __init__(self, gate: TierFeatureGate | None = None) -> None:
        self._gate = gate or TierFeatureGate()

    def assert_metered_job(self, tenant: TenantConfig, job_type: str) -> None:
        feature = METERED_JOB_ENTITLEMENTS.get(job_type)
        if feature is None:
            return
        assert_feature_allowed(tenant.tier.value, feature)

    def can_record_metered_job(self, tenant: TenantConfig, job_type: str) -> bool:
        try:
            self.assert_metered_job(tenant, job_type)
        except EntitlementError:
            return False
        return True
