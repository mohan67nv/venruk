"""Sprint 1.5 — Platform Core hardening (ENG-0000, ENG-0007, ENG-0008, ENG-0100)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import (
    get_platform_core_coordinator,
    reset_platform_core_coordinator,
)
from venruk.contracts import list_contract_descriptors
from venruk.contracts.intelligence_bundle import (
    INTELLIGENCE_BUNDLE_SCHEMA_VERSION,
    validate_intelligence_bundle,
)
from venruk.intelligence.coordinator import (
    IntelligenceCoordinator,
    get_intelligence_coordinator,
    reset_intelligence_coordinator,
)
from venruk.platform.eng_capability_registry import (
    get_eng_capability_registry,
    reset_eng_capability_registry,
)
from venruk.plugins.registry import reset_registry
from venruk.plugins.platform_registry import reset_platform_plugin_registry
from venruk.platform.event_spine import reset_event_spine_router
from venruk.scanners.registry import reset_scanner_registry
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()


def test_eng_0008_full_catalog_has_116_capabilities() -> None:
    reg = get_eng_capability_registry()
    assert len(reg.list_ids()) == 116
    assert reg.get("ENG-0907").layer == "future_evolution"


def test_eng_0008_intelligence_registration_api() -> None:
    reg = get_eng_capability_registry()
    ids = reg.register_intelligence_capabilities()
    assert len(ids) == 15
    assert reg.get("ENG-0100").module == "venruk.intelligence.coordinator"


def test_eng_0100_intelligence_coordinator_registers_layer() -> None:
    coord = get_intelligence_coordinator()
    ids = coord.registered_intelligence_ids()
    assert "ENG-0100" in ids
    assert "ENG-0113" in ids
    assert coord.core_coordinator.capability_registry.get("ENG-0100").eng_id == "ENG-0100"


def test_eng_0007_intelligence_bundle_contract_descriptor() -> None:
    descriptors = list_contract_descriptors()
    names = {d.name for d in descriptors}
    assert "IntelligenceBundle" in names
    bundle_desc = next(d for d in descriptors if d.name == "IntelligenceBundle")
    assert bundle_desc.schema_version == INTELLIGENCE_BUNDLE_SCHEMA_VERSION


def test_intelligence_bundle_validation_rejects_incomplete_shape() -> None:
    with pytest.raises(ValueError, match="missing domains"):
        validate_intelligence_bundle({"repository": {}})


def test_eng_0000_derive_intelligence_seam(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')
    ws = create_workspace(root, persist=False, notify_runtime=False)

    core = get_platform_core_coordinator()
    bundle = core.derive_intelligence(ws, project_root=root)
    data = bundle.to_dict()
    validate_intelligence_bundle(data)
    assert set(data) == {
        "repository",
        "engineering",
        "delivery",
        "risk",
        "recommendations",
        "knowledge_graph",
    }


def test_face_service_uses_platform_core_intelligence_seam(tmp_path: Path) -> None:
    from venruk.app.face_service import FaceService

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    service = FaceService()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    views = service.list_views(ws)
    assert len(views) >= 1

    reg = get_eng_capability_registry()
    assert reg.get("ENG-0100").module == "venruk.intelligence.coordinator"
    assert isinstance(get_intelligence_coordinator(), IntelligenceCoordinator)
