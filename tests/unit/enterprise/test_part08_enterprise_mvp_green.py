"""Part 08 Enterprise — MVP completeness: capability bindings + deferrals documented."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.enterprise.coordinator import get_enterprise_coordinator, reset_enterprise_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry

# In-scope (0809 Capability Packs, 0813 Analytics → Gen6 deferrals)
_IN_SCOPE = (
    "ENG-0800", "ENG-0801", "ENG-0802", "ENG-0803", "ENG-0804", "ENG-0805",
    "ENG-0806", "ENG-0807", "ENG-0808", "ENG-0810", "ENG-0811", "ENG-0812",
    "ENG-0814", "ENG-0815",
)
_DEFERRED = ("ENG-0809", "ENG-0813")


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_enterprise_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_enterprise_coordinator()


def test_in_scope_enterprise_capabilities_bound(tmp_path: Path) -> None:
    coord = get_enterprise_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _IN_SCOPE:
        rec = registry.get(eng_id)
        assert rec.module.startswith("venruk."), f"{eng_id} unbound: {rec.module}"
        assert rec.status in {"partial", "implemented"}


def test_deferred_enterprise_capabilities_not_falsely_implemented(tmp_path: Path) -> None:
    coord = get_enterprise_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _DEFERRED:
        rec = registry.get(eng_id)
        assert rec.status in {"missing", "partial"}


def test_enterprise_health_and_modules_importable(tmp_path: Path) -> None:
    import importlib

    coord = get_enterprise_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _IN_SCOPE:
        module = registry.get(eng_id).module
        importlib.import_module(module)  # must import cleanly
