"""Shared tier-guard helpers for /v1/api BFF routes."""
from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

from venruk.platform.problem_details import ProblemDetail
from venruk.platform.tier_gate import BYOK_UNLOCKED_DOMAINS, Tier, TenantConfig

DEFAULT_PROJECT_ROOT = Path(".").resolve()

# Maps domain name → minimum required tier (when BYOK not present)
_DOMAIN_MIN_TIER: dict[str, set[Tier]] = {
    "organization": {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "memory": {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "threat": {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    # Align with product.execution entitlement (Pro / trial → Pro header).
    "remediation": {Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "conversation": {Tier.BUSINESS, Tier.ENTERPRISE},
    "prediction": {Tier.BUSINESS, Tier.ENTERPRISE},
    "business": {Tier.BUSINESS, Tier.ENTERPRISE},
    "repository": {Tier.ENTERPRISE},
    "quality": {Tier.ENTERPRISE},
    "ownership": {Tier.ENTERPRISE},
    "enterprise": {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
}

_TIER_RANK: dict[Tier, int] = {
    Tier.COMMUNITY: 0,
    Tier.FREE: 1,
    Tier.PRO: 2,
    Tier.TEAM: 3,
    Tier.BUSINESS: 4,
    Tier.ENTERPRISE: 5,
}


def _minimum_tier_label(allowed: set[Tier]) -> str:
    return min(allowed, key=lambda tier: _TIER_RANK.get(tier, 99)).value


def _parse_tenant_config(
    x_venruk_tier: str | None,
    x_venruk_byok: str | None,
) -> TenantConfig:
    try:
        tier = Tier(x_venruk_tier.lower()) if x_venruk_tier else Tier.COMMUNITY
    except ValueError:
        tier = Tier.COMMUNITY
    byok = (x_venruk_byok or "").lower() in {"1", "true", "yes"}
    return TenantConfig(tier=tier, byok_key_configured=byok)


def _require_domain(domain: str, tenant: TenantConfig) -> None:
    """Raise 403 ProblemDetail if this tenant cannot access the domain."""
    allowed_tiers = _DOMAIN_MIN_TIER.get(domain)
    if allowed_tiers is None:
        return  # base domain, always allowed

    # BYOK unlocks some domains on any tier
    if tenant.byok_key_configured and domain in BYOK_UNLOCKED_DOMAINS:
        return

    if tenant.tier not in allowed_tiers:
        minimum = _minimum_tier_label(allowed_tiers)
        pd = ProblemDetail(
            type="https://venruk.dev/errors/domain-not-available",
            title="Domain not available for your tier",
            status=403,
            detail=(
                f"The '{domain}' intelligence domain requires tier "
                f"{minimum}+. Current tier: {tenant.tier.value}."
            ),
        )
        raise HTTPException(status_code=403, detail=pd.to_dict())
