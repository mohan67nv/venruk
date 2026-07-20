"""ENG-0808 — Licensing Platform — tier + seat metering (Sprint 7)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.enterprise.result import LicenseCheckResult
from venruk.platform.billing import MeteredJobEvent, resolve_billing_meter
from venruk.platform.tier_gate import TenantConfig, Tier, TierFeatureGate

_TIER_SEAT_LIMITS: dict[Tier, int] = {
    Tier.COMMUNITY: 3,
    Tier.FREE: 5,
    Tier.PRO: 25,
    Tier.TEAM: 100,
    Tier.BUSINESS: 500,
    Tier.ENTERPRISE: 10_000,
}


@dataclass(frozen=True)
class EntitlementRecord:
    tenant_id: str
    tier: Tier
    seats_used: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "tier": self.tier.value,
            "seats_used": self.seats_used,
        }


class LicensingPlatform:
    """MVP licensing — tier entitlements + metered job billing integration."""

    ENG_ID = "ENG-0808"

    def __init__(self, *, gate: TierFeatureGate | None = None) -> None:
        self._gate = gate or TierFeatureGate()
        self._seat_usage: dict[str, int] = {}

    def check_entitlement(self, tenant: TenantConfig) -> LicenseCheckResult:
        limit = _TIER_SEAT_LIMITS.get(tenant.tier, 3)
        used = self._seat_usage.get(tenant.tenant_id, 1)
        entitled = used <= limit or tenant.tier in {Tier.ENTERPRISE, Tier.BUSINESS}
        return LicenseCheckResult(
            tenant_id=tenant.tenant_id,
            tier=tenant.tier.value,
            entitled=entitled,
            seat_limit=limit,
            seats_used=used,
            metering_enabled=True,
        )

    def enforce_tier_domain(self, tenant: TenantConfig, domain: str) -> None:
        """Align licensing with TierFeatureGate domain matrix."""
        if domain not in self._gate.get_available_domains(tenant):
            raise PermissionError(
                f"Tier {tenant.tier.value} not entitled to domain '{domain}'"
            )

    def record_seat_usage(self, tenant_id: str, seats: int) -> EntitlementRecord:
        self._seat_usage[tenant_id] = max(0, seats)
        tier = TenantConfig(tenant_id=tenant_id).tier
        return EntitlementRecord(tenant_id=tenant_id, tier=tier, seats_used=seats)

    def record_metered_job(self, event: MeteredJobEvent) -> dict[str, Any]:
        return resolve_billing_meter().record_job(event)

    def tier_for_tenant(self, tenant_id: str, *, tier: str | None = None) -> TenantConfig:
        try:
            resolved = Tier((tier or "community").lower())
        except ValueError:
            resolved = Tier.COMMUNITY
        return TenantConfig(tenant_id=tenant_id, tier=resolved)
