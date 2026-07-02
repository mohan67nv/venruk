"""P6-6 — EU/US region cells and tenant residency enforcement."""
from __future__ import annotations

import pytest

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.region_cells import EU_CELL, US_CELL, assert_tenant_in_cell, resolve_cell
from venruk.store.exceptions import DataResidencyViolationError


def test_provision_eu_tenant_locks_residency() -> None:
    plane = SaaSControlPlane()
    tenant = plane.provision_eu("acme-eu", "Acme EU GmbH")
    assert tenant.region == "eu-west-1"
    assert tenant.data_residency == "eu"
    plane.assert_tenant_cell("acme-eu", "eu-west-1")


def test_eu_tenant_rejected_in_us_cell() -> None:
    plane = SaaSControlPlane()
    plane.provision_eu("acme-eu", "Acme EU GmbH")
    with pytest.raises(DataResidencyViolationError):
        plane.assert_tenant_cell("acme-eu", "us-east-1")


def test_us_default_region_on_provision() -> None:
    plane = SaaSControlPlane()
    tenant = plane.provision("acme-us", "Acme US")
    assert tenant.region == "us-east-1"
    assert tenant.data_residency == "us"
    assert resolve_cell(tenant.region) == US_CELL


def test_private_cell_provisioning() -> None:
    plane = SaaSControlPlane()
    tenant = plane.provision_private_cell("bank-private", "Private Bank")
    assert tenant.region == "on-prem"
    demo = plane.residency_demo("bank-private", cloud_region="on-prem")
    assert demo["active_cell"]["private"] is True


def test_residency_demo_payload_for_eu() -> None:
    plane = SaaSControlPlane()
    plane.provision_eu("demo-eu", "Demo EU")
    payload = plane.residency_demo("demo-eu", cloud_region="eu-west-1")
    assert payload["active_cell"]["cell_id"] == EU_CELL.cell_id
    assert payload["data_never_leaves_cell"] is True


def test_assert_tenant_in_cell_direct() -> None:
    assert_tenant_in_cell("eu", EU_CELL)
    with pytest.raises(DataResidencyViolationError):
        assert_tenant_in_cell("us", EU_CELL)
