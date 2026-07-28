"""Part 06 Presentation — MVP completeness: coordinator render + capability bindings."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.experience.coordinator import reset_experience_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.presentation.coordinator import get_presentation_coordinator, reset_presentation_coordinator
from venruk.projections.models import ViewKind
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace

# Deferred by design (Gen6–Gen8): Widget SDK, Slack/Teams, Wallboard, Mobile
_DEFERRED = ("ENG-0404", "ENG-0415", "ENG-0416", "ENG-0417")
_IN_SCOPE = ("ENG-0400", "ENG-0405", "ENG-0406", "ENG-0407", "ENG-0409", "ENG-0412", "ENG-0414")


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_experience_coordinator, reset_presentation_coordinator,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_experience_coordinator, reset_presentation_coordinator,
    ):
        r()


def test_in_scope_presentation_capabilities_bound(tmp_path: Path) -> None:
    coord = get_presentation_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _IN_SCOPE:
        rec = registry.get(eng_id)
        assert rec.module.startswith("venruk."), f"{eng_id} unbound: {rec.module}"


def test_render_via_platform_core_present(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(input())\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    core = get_platform_core_coordinator()
    result = core.present(ws, "engineering", tenant=TenantConfig(tier=Tier.BUSINESS), project_root=root)
    assert result.view.get("kind") == "engineering"
    assert result.version == "presentation-result/1.0"
    assert result.composition_strategy in {"adaptive", "static"}


def test_static_and_adaptive_render(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    coord = get_presentation_coordinator(project_root=root)

    community = coord.render_view(ws, ViewKind.ENGINEERING, tenant=TenantConfig(tier=Tier.COMMUNITY), use_cache=False)
    assert community.composition_strategy == "static"

    business = coord.render_view(ws, ViewKind.ENGINEERING, tenant=TenantConfig(tier=Tier.BUSINESS), use_cache=False)
    assert business.composition_strategy == "adaptive"
    assert business.layout is not None


def test_deferred_presentation_capabilities_not_falsely_implemented(tmp_path: Path) -> None:
    coord = get_presentation_coordinator(project_root=tmp_path)
    registry = coord.core_coordinator.capability_registry
    for eng_id in _DEFERRED:
        rec = registry.get(eng_id)
        assert rec.status in {"missing", "partial"}, f"{eng_id} should be deferred, got {rec.status}"
