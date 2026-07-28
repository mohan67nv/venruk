"""Phase 11.0 — static catalog sync for false-missing ENG entries."""
from __future__ import annotations

import importlib

import pytest

from venruk.engineering_os.coordinator import get_engineering_os_coordinator, reset_engineering_os_coordinator
from venruk.enterprise.coordinator import get_enterprise_coordinator, reset_enterprise_coordinator
from venruk.platform.eng_capability_catalog import full_catalog
from venruk.platform.eng_capability_registry import get_eng_capability_registry, reset_eng_capability_registry


_CATALOG_SYNC_IDS = (
    ("ENG-0700", "venruk.engineering_os.coordinator"),
    ("ENG-0710", "venruk.engineering_os.capability_runtime"),
    ("ENG-0712", "venruk.engineering_os.command_bus"),
    ("ENG-0714", "venruk.engineering_os.feature_flags"),
    ("ENG-0800", "venruk.enterprise.coordinator"),
    ("ENG-0808", "venruk.enterprise.licensing"),
    ("ENG-0812", "venruk.enterprise.portfolio"),
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()
    reset_enterprise_coordinator()
    yield
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()
    reset_enterprise_coordinator()


@pytest.mark.parametrize("eng_id,module_path", _CATALOG_SYNC_IDS)
def test_static_catalog_partial_with_module(eng_id: str, module_path: str) -> None:
    rec = full_catalog()[eng_id]
    assert rec.status == "partial", f"{eng_id} static status={rec.status}"
    assert rec.module == module_path


@pytest.mark.parametrize("eng_id,module_path", _CATALOG_SYNC_IDS)
def test_catalog_modules_importable(eng_id: str, module_path: str) -> None:
    importlib.import_module(module_path)


def test_runtime_registry_matches_static_after_coordinator_init() -> None:
    get_engineering_os_coordinator()
    get_enterprise_coordinator()
    registry = get_eng_capability_registry()
    for eng_id, module_path in _CATALOG_SYNC_IDS:
        runtime = registry.get(eng_id)
        static = full_catalog()[eng_id]
        assert runtime.status == static.status == "partial"
        assert runtime.module == static.module == module_path
