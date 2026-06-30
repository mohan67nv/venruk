"""FND2 — data residency policy and write-time enforcement."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from venruk.contracts.snapshot import DataResidency, IntelligenceSnapshot
from venruk.store.exceptions import DataResidencyViolationError

ResidencyRegion = Literal["eu", "us", "apac", "other"]

_REGION_ALIASES: dict[str, ResidencyRegion] = {
    "eu": "eu",
    "eu-west-1": "eu",
    "eu-central-1": "eu",
    "us": "us",
    "us-east-1": "us",
    "us-west-2": "us",
    "apac": "apac",
    "ap-southeast-1": "apac",
    "other": "other",
}


def normalize_residency(value: str) -> ResidencyRegion:
    """Map tenant region strings to canonical residency buckets."""
    key = value.strip().lower()
    if key in _REGION_ALIASES:
        return _REGION_ALIASES[key]
    if key.startswith("eu"):
        return "eu"
    if key.startswith("us"):
        return "us"
    if key.startswith("ap"):
        return "apac"
    return "other"


@dataclass(frozen=True)
class OrgDataPolicy:
    org_id: str
    allowed_residencies: frozenset[str]


@dataclass(frozen=True)
class StoreResidencyPolicy:
    """Physical store location — snapshots must match allowed residencies."""

    store_id: str
    allowed_residencies: frozenset[str]


def org_policy_for_tenant(tenant_id: str, data_residency: str) -> OrgDataPolicy:
    region = normalize_residency(data_residency)
    return OrgDataPolicy(org_id=tenant_id, allowed_residencies=frozenset({region}))


def resolve_data_residency(project_root: Path | str, tenant_id: str = "default") -> DataResidency:
    """Resolve tenant data residency from config (defaults to us)."""
    try:
        from venruk.core.config import load_config

        config = load_config(Path(project_root))
        raw = getattr(config.deployment, "data_residency", None) or "us"
        return normalize_residency(str(raw))  # type: ignore[return-value]
    except Exception:
        return "us"


def enforce_snapshot_residency(
    snapshot: IntelligenceSnapshot,
    org_policy: OrgDataPolicy,
    *,
    store_policy: StoreResidencyPolicy | None = None,
) -> None:
    """Hard-fail when snapshot residency violates org or store policy."""
    residency = normalize_residency(snapshot.data_residency)
    if residency not in org_policy.allowed_residencies:
        raise DataResidencyViolationError(
            f"Snapshot residency={residency!r} not allowed by org policy="
            f"{sorted(org_policy.allowed_residencies)!r} (org_id={org_policy.org_id})"
        )
    if store_policy is not None and residency not in store_policy.allowed_residencies:
        raise DataResidencyViolationError(
            f"Snapshot residency={residency!r} not allowed by store "
            f"{store_policy.store_id!r} (allowed={sorted(store_policy.allowed_residencies)!r})"
        )
