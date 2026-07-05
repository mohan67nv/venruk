"""ENG-0809 — Capability Packs (Gen6, flag-gated: gen6_capability_packs).

Enterprise feature packaging — bundles of ENG-* capabilities with tier and
licensing gates. Composes Licensing Platform (ENG-0808) and the ENG-0008
capability registry. Does not duplicate marketplace connector logic (ENG-0810).

Gated behind ``gen6_capability_packs`` (default OFF).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.enterprise.licensing import LicensingPlatform
from venruk.platform.eng_capability_registry import EngCapabilityRegistry
from venruk.platform.tier_gate import TenantConfig, Tier

CAPABILITY_PACK_VERSION = "capability-pack/1.0"
_FLAG = "gen6_capability_packs"


class CapabilityPackError(Exception):
    """Raised on unknown packs, entitlement failures, or invalid specs."""


@dataclass(frozen=True)
class CapabilityPackSpec:
    pack_id: str
    name: str
    description: str
    eng_ids: tuple[str, ...]
    min_tier: Tier
    domains: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "name": self.name,
            "description": self.description,
            "eng_ids": list(self.eng_ids),
            "min_tier": self.min_tier.value,
            "domains": list(self.domains),
            "version": CAPABILITY_PACK_VERSION,
        }


# Canonical packs aligned with VPAS Part 02 §8 Capability Packs.
_CANONICAL_PACKS: tuple[CapabilityPackSpec, ...] = (
    CapabilityPackSpec(
        "security-pack",
        "Security Pack",
        "Security intelligence, policy, and governance capabilities",
        ("ENG-0103", "ENG-0113", "ENG-0805", "ENG-0806"),
        Tier.TEAM,
        domains=("security",),
    ),
    CapabilityPackSpec(
        "architecture-pack",
        "Architecture Pack",
        "Architecture intelligence and engineering topology",
        ("ENG-0104", "ENG-0102", "ENG-0114"),
        Tier.PRO,
        domains=("architecture",),
    ),
    CapabilityPackSpec(
        "quality-pack",
        "Quality Pack",
        "Quality intelligence and delivery metrics",
        ("ENG-0105", "ENG-0106"),
        Tier.PRO,
        domains=("engineering", "delivery"),
    ),
    CapabilityPackSpec(
        "compliance-pack",
        "Compliance Pack",
        "Compliance management, audit, and residency",
        ("ENG-0806", "ENG-0807", "ENG-0814"),
        Tier.BUSINESS,
        domains=("security",),
    ),
    CapabilityPackSpec(
        "enterprise-pack",
        "Enterprise Pack",
        "Full enterprise platform — org, portfolio, licensing, fleet",
        ("ENG-0800", "ENG-0801", "ENG-0812", "ENG-0811", "ENG-0815"),
        Tier.ENTERPRISE,
        domains=("organization", "memory", "conversation", "prediction", "business", "threat"),
    ),
)

_TIER_ORDER = (
    Tier.COMMUNITY,
    Tier.FREE,
    Tier.PRO,
    Tier.TEAM,
    Tier.BUSINESS,
    Tier.ENTERPRISE,
)


def _tier_at_least(tenant_tier: Tier, required: Tier) -> bool:
    return _TIER_ORDER.index(tenant_tier) >= _TIER_ORDER.index(required)


class CapabilityPackRuntime:
    """ENG-0809 — enterprise capability pack resolution."""

    ENG_ID = "ENG-0809"

    def __init__(
        self,
        *,
        flags: Any | None = None,
        licensing: LicensingPlatform | None = None,
        registry: EngCapabilityRegistry | None = None,
    ) -> None:
        if flags is None:
            from venruk.engineering_os.feature_flags import FeatureFlagsRuntime

            flags = FeatureFlagsRuntime()
        self._flags = flags
        self._licensing = licensing or LicensingPlatform()
        if registry is None:
            from venruk.platform.eng_capability_registry import get_eng_capability_registry

            registry = get_eng_capability_registry()
        self._registry = registry
        self._packs: dict[str, CapabilityPackSpec] = {p.pack_id: p for p in _CANONICAL_PACKS}

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)

    def _guard(self) -> None:
        if not self.enabled:
            raise PermissionError(
                f"Feature flag '{_FLAG}' is disabled — Capability Packs unavailable"
            )

    def list_packs(self) -> list[dict[str, Any]]:
        self._guard()
        return [spec.to_dict() for spec in self._packs.values()]

    def get_pack(self, pack_id: str) -> CapabilityPackSpec:
        self._guard()
        spec = self._packs.get(pack_id)
        if spec is None:
            raise CapabilityPackError(f"unknown capability pack: {pack_id}")
        return spec

    def check_entitlement(self, tenant: TenantConfig, pack_id: str) -> dict[str, Any]:
        self._guard()
        spec = self.get_pack(pack_id)
        license_check = self._licensing.check_entitlement(tenant)
        tier_ok = _tier_at_least(tenant.tier, spec.min_tier)
        domain_ok = True
        domain_errors: list[str] = []
        for domain in spec.domains:
            try:
                self._licensing.enforce_tier_domain(tenant, domain)
            except PermissionError as exc:
                domain_ok = False
                domain_errors.append(str(exc))
        entitled = license_check.entitled and tier_ok and domain_ok
        return {
            "pack_id": pack_id,
            "entitled": entitled,
            "tier_ok": tier_ok,
            "domain_ok": domain_ok,
            "license": license_check.to_dict(),
            "min_tier": spec.min_tier.value,
            "tenant_tier": tenant.tier.value,
            "domain_errors": domain_errors,
        }

    def resolve_for_tenant(self, tenant: TenantConfig) -> list[dict[str, Any]]:
        """Return all packs with entitlement status for a tenant."""
        self._guard()
        return [
            {**spec.to_dict(), "entitlement": self.check_entitlement(tenant, spec.pack_id)}
            for spec in self._packs.values()
        ]

    def enabled_eng_ids(self, tenant: TenantConfig) -> list[str]:
        """Union of ENG IDs from all entitled packs."""
        self._guard()
        ids: list[str] = []
        for spec in self._packs.values():
            ent = self.check_entitlement(tenant, spec.pack_id)
            if ent["entitled"]:
                ids.extend(spec.eng_ids)
        return sorted(set(ids))

    def validate_pack(self, pack_id: str) -> dict[str, Any]:
        """Verify all ENG IDs in a pack exist in the capability registry."""
        self._guard()
        spec = self.get_pack(pack_id)
        missing: list[str] = []
        bound: list[dict[str, str]] = []
        for eng_id in spec.eng_ids:
            rec = self._registry.get(eng_id)
            if rec.status == "missing" and not rec.module:
                missing.append(eng_id)
            else:
                bound.append({"eng_id": eng_id, "module": rec.module, "status": rec.status})
        return {
            "pack_id": pack_id,
            "valid": len(missing) == 0,
            "missing": missing,
            "bound": bound,
            "eng_count": len(spec.eng_ids),
        }


_runtime: CapabilityPackRuntime | None = None


def get_capability_pack_runtime() -> CapabilityPackRuntime:
    global _runtime
    if _runtime is None:
        _runtime = CapabilityPackRuntime()
    return _runtime


def reset_capability_pack_runtime() -> None:
    global _runtime
    _runtime = None
