"""Part 07 Engineering OS — MVP completeness: capability bindings + OS-only dispatch seam."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.app.job_orchestrator import reset_job_orchestrator
from venruk.engineering_os.coordinator import (
    get_engineering_os_coordinator,
    reset_engineering_os_coordinator,
)
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.event_spine import reset_event_spine_router

# In-scope OS capabilities (0709 licensing→Sprint7, 0717 cluster/0720/0721→Gen6 deferrals)
_IN_SCOPE = (
    "ENG-0700", "ENG-0701", "ENG-0702", "ENG-0703", "ENG-0704", "ENG-0705",
    "ENG-0706", "ENG-0708", "ENG-0710", "ENG-0711", "ENG-0712", "ENG-0713",
    "ENG-0714", "ENG-0719",
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_event_spine_router, reset_job_orchestrator, reset_engineering_os_coordinator,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_event_spine_router, reset_job_orchestrator, reset_engineering_os_coordinator,
    ):
        r()


def test_in_scope_os_capabilities_bound(tmp_path: Path) -> None:
    coord = get_engineering_os_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _IN_SCOPE:
        rec = registry.get(eng_id)
        assert rec.module.startswith("venruk."), f"{eng_id} unbound: {rec.module}"
        assert rec.status in {"partial", "implemented"}


def test_os_health_reports_full_surface(tmp_path: Path) -> None:
    coord = get_engineering_os_coordinator(project_root=tmp_path)
    health = coord.health()
    assert health["schema"] == "engineering_os_health/1.0"
    assert "scan.run" in health["commands"]
    assert len(health["event_routes"]) == 3


def test_platform_core_operate_is_os_seam(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    core = get_platform_core_coordinator()
    result = core.operate("workspace.build", payload={"project_root": str(root)}, project_root=root)
    assert result.status == "succeeded"
    assert result.version == "command-result/1.0"
