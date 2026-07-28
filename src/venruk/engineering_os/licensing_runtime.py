"""ENG-0709 — Licensing Runtime — capability dispatch entitlement enforcement."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.platform.tier_gate import TenantConfig, Tier, TierFeatureGate


class LicenseViolationError(PermissionError):
    """Raised when a tenant invokes a capability they are not entitled to."""

    def __init__(self, tenant_id: str, capability_id: str, *, tier: str = "") -> None:
        self.tenant_id = tenant_id
        self.capability_id = capability_id
        self.tier = tier
        super().__init__(
            f"Tenant {tenant_id!r} (tier={tier or 'unknown'}) not entitled to {capability_id}"
        )


_OS_CAPABILITY_TIERS: dict[str, set[Tier]] = {
    "ENG-0710": {Tier.COMMUNITY, Tier.FREE, Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "ENG-0712": {Tier.COMMUNITY, Tier.FREE, Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "ENG-0717": {Tier.BUSINESS, Tier.ENTERPRISE},
}


class LicensingRuntime:
    """ENG-0709 — runtime license enforcement at capability dispatch."""

    ENG_ID = "ENG-0709"

    def __init__(self, *, gate: TierFeatureGate | None = None) -> None:
        self._gate = gate or TierFeatureGate()

    def _tenant_config(self, tenant_id: str, *, tier: str | None = None) -> TenantConfig:
        try:
            resolved = Tier((tier or "community").lower())
        except ValueError:
            resolved = Tier.COMMUNITY
        return TenantConfig(tenant_id=tenant_id, tier=resolved)

    def check_entitlement(
        self,
        tenant_id: str,
        capability_id: str,
        *,
        tier: str | None = None,
    ) -> bool:
        """Return True if tenant tier entitles this capability."""
        tenant = self._tenant_config(tenant_id, tier=tier)
        allowed = _OS_CAPABILITY_TIERS.get(capability_id)
        if allowed is None:
            return True
        return tenant.tier in allowed

    def enforce(
        self,
        tenant_id: str,
        capability_id: str,
        *,
        tier: str | None = None,
    ) -> None:
        """Raise LicenseViolationError if not entitled."""
        tenant = self._tenant_config(tenant_id, tier=tier)
        if not self.check_entitlement(tenant_id, capability_id, tier=tenant.tier.value):
            raise LicenseViolationError(
                tenant_id,
                capability_id,
                tier=tenant.tier.value,
            )

    def get_entitled_capabilities(
        self,
        tenant_id: str,
        *,
        tier: str | None = None,
    ) -> list[str]:
        """Return ENG-* IDs this tenant may invoke."""
        tenant = self._tenant_config(tenant_id, tier=tier)
        return [
            eng_id
            for eng_id, tiers in _OS_CAPABILITY_TIERS.items()
            if tenant.tier in tiers
        ]

    def snapshot(self) -> dict[str, Any]:
        return {
            "eng_id": self.ENG_ID,
            "schema": "licensing_runtime/1.0",
            "capability_tiers": {
                k: [t.value for t in v] for k, v in _OS_CAPABILITY_TIERS.items()
            },
        }
