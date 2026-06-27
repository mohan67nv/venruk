"""P6-6 — regional deployment cells and residency enforcement."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.store.exceptions import DataResidencyViolationError
from venruk.store.residency import ResidencyRegion, normalize_residency

DEFAULT_US_REGION = "us-east-1"


@dataclass(frozen=True)
class RegionCell:
    cell_id: str
    cloud_region: str
    residency: ResidencyRegion
    private: bool = False

    def to_dict(self) -> dict[str, str | bool]:
        return {
            "cell_id": self.cell_id,
            "cloud_region": self.cloud_region,
            "residency": self.residency,
            "private": self.private,
        }


EU_CELL = RegionCell("eu-cell-1", "eu-west-1", "eu")
US_CELL = RegionCell("us-cell-1", DEFAULT_US_REGION, "us")
APAC_CELL = RegionCell("apac-cell-1", "ap-southeast-1", "apac")
PRIVATE_CELL = RegionCell("private-cell-1", "on-prem", "other", private=True)

_CELLS_BY_REGION: dict[str, RegionCell] = {
    EU_CELL.cloud_region: EU_CELL,
    US_CELL.cloud_region: US_CELL,
    APAC_CELL.cloud_region: APAC_CELL,
    PRIVATE_CELL.cloud_region: PRIVATE_CELL,
}


def resolve_cell(cloud_region: str) -> RegionCell:
    key = cloud_region.strip().lower()
    if key in _CELLS_BY_REGION:
        return _CELLS_BY_REGION[key]
    residency = normalize_residency(key)
    if residency == "eu":
        return EU_CELL
    if residency == "us":
        return US_CELL
    if residency == "apac":
        return APAC_CELL
    return PRIVATE_CELL


def default_residency_for_region(cloud_region: str) -> ResidencyRegion:
    return resolve_cell(cloud_region).residency


def assert_tenant_in_cell(tenant_residency: str, cell: RegionCell) -> None:
    """Ensure tenant data residency matches the active deployment cell."""
    tenant_bucket = normalize_residency(tenant_residency)
    if tenant_bucket != cell.residency:
        raise DataResidencyViolationError(
            f"Tenant residency={tenant_bucket!r} cannot run in cell "
            f"{cell.cell_id!r} (residency={cell.residency!r})"
        )


def residency_demo_payload(tenant_id: str, *, cloud_region: str) -> dict[str, object]:
    """Procurement/residency demo envelope for privacy officer review."""
    cell = resolve_cell(cloud_region)
    return {
        "tenant_id": tenant_id,
        "active_cell": cell.to_dict(),
        "data_never_leaves_cell": cell.residency != "other" or cell.private,
        "supported_public_regions": [EU_CELL.cloud_region, US_CELL.cloud_region, APAC_CELL.cloud_region],
    }
