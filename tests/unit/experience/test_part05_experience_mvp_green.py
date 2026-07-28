"""Part 05 Experience — MVP completeness: all in-scope capabilities bound; clean compose API."""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.experience.coordinator import get_experience_coordinator, reset_experience_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace

_IN_SCOPE = (
    "ENG-0300", "ENG-0301", "ENG-0302", "ENG-0303", "ENG-0304",
    "ENG-0305", "ENG-0306", "ENG-0307", "ENG-0308", "ENG-0309", "ENG-0310",
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()


def test_in_scope_experience_capabilities_bound(tmp_path: Path) -> None:
    coord = get_experience_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _IN_SCOPE:
        rec = registry.get(eng_id)
        assert rec.module and rec.module != "", f"{eng_id} unbound"
        assert rec.status in {"partial", "implemented"}


def test_eng_0311_analytics_documented_deferral(tmp_path: Path) -> None:
    """ENG-0311 Experience Analytics is an explicit Gen6 deferral (not silently missing)."""
    coord = get_experience_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    rec = registry.get("ENG-0311")
    assert rec.status in {"missing", "partial"}  # deferred by design (ADR-013)


def test_adaptive_compose_uses_public_api() -> None:
    """No reach-through into private _experience attribute in the coordinator."""
    import venruk.experience.coordinator as mod

    source = Path(inspect.getsourcefile(mod)).read_text(encoding="utf-8")
    assert "._experience" not in source
    assert "compose_personalized" in source


def test_compose_adaptive_and_static(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("password = 'x'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    coord = get_experience_coordinator(project_root=root)

    business = coord.compose(ws, mode_id="engineering", query="fix security", tenant=TenantConfig(tier=Tier.BUSINESS))
    assert business.composition_strategy == "adaptive"
    assert business.widget_ids

    community = coord.compose(ws, mode_id="engineering", tenant=TenantConfig(tier=Tier.COMMUNITY))
    assert community.composition_strategy == "static"
    assert community.widget_ids
