"""Phase 11.1 — ENG-0709 Licensing Runtime + ENG-0721 Upgrade Manager."""
from __future__ import annotations

import pytest

from venruk.engineering_os.coordinator import get_engineering_os_coordinator, reset_engineering_os_coordinator
from venruk.engineering_os.licensing_runtime import LicenseViolationError, LicensingRuntime
from venruk.engineering_os.upgrade_manager import UpgradeManager
from venruk.platform.eng_capability_registry import reset_eng_capability_registry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()
    yield
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()


def test_licensing_runtime_blocks_unentitled_cluster_for_community() -> None:
    runtime = LicensingRuntime()
    assert runtime.check_entitlement("tenant-free", "ENG-0717", tier="community") is False
    with pytest.raises(LicenseViolationError):
        runtime.enforce("tenant-free", "ENG-0717", tier="community")


def test_licensing_runtime_allows_entitled_capability_for_pro() -> None:
    runtime = LicensingRuntime()
    assert runtime.check_entitlement("tenant-pro", "ENG-0710", tier="pro") is True
    runtime.enforce("tenant-pro", "ENG-0710", tier="pro")


def test_os_coordinator_invoke_respects_licensing() -> None:
    coord = get_engineering_os_coordinator()
    result = coord.invoke_capability("ENG-0717", tenant_id="t1", tier="community")
    assert result.status == "forbidden"


def test_upgrade_manager_pre_upgrade_check_passes_clean_state() -> None:
    mgr = UpgradeManager()
    readiness = mgr.pre_upgrade_check("11.0.0")
    assert readiness.ready is True
    assert not readiness.blockers


def test_upgrade_manager_post_upgrade_verify_calls_coordinator_health() -> None:
    mgr = UpgradeManager()
    assert mgr.post_upgrade_verify() is True
