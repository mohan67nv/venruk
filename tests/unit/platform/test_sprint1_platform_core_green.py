"""Sprint 1 — Platform Core architecture tests (ENG-0000, ENG-0008)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import (
    PlatformCoreCoordinator,
    get_platform_core_coordinator,
    reset_platform_core_coordinator,
)
from venruk.contracts import (
    CONTRACT_PLANE_VERSION,
    ENG_CAPABILITY_SCHEMA_VERSION,
    WORKSPACE_MEMORY_SCHEMA_VERSION,
    EngCapabilityDescriptor,
    WorkspaceMemorySession,
    list_contract_descriptors,
)
from venruk.platform.eng_capability_registry import (
    EngCapabilityRegistry,
    get_eng_capability_registry,
    reset_eng_capability_registry,
)
from venruk.platform.event_spine import EventBusKind, get_event_spine_router, reset_event_spine_router
from venruk.platform.policy_integration import ensure_platform_policies_loaded, policy_capability_binding
from venruk.plugins.platform_registry import get_platform_plugin_registry, reset_platform_plugin_registry
from venruk.plugins.registry import reset_registry
from venruk.scanners.registry import get_scanner_registry, reset_scanner_registry


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()


def test_eng_0008_capability_registry_resolves_self() -> None:
    reg = get_eng_capability_registry()
    rec = reg.get("ENG-0008")
    assert rec.name == "Capability Registry"
    assert rec.module == "venruk.platform.eng_capability_registry"
    assert rec.layer == "platform_core"


def test_eng_capability_registry_lists_platform_core() -> None:
    reg = get_eng_capability_registry()
    core_ids = {r.eng_id for r in reg.platform_core()}
    assert "ENG-0000" in core_ids
    assert "ENG-0011" in core_ids
    assert len(core_ids) == 12


def test_platform_core_coordinator_exposes_services() -> None:
    coord = get_platform_core_coordinator()
    assert isinstance(coord, PlatformCoreCoordinator)
    assert coord.capability_registry.get("ENG-0008").eng_id == "ENG-0008"
    assert coord.scan_service is not None
    assert coord.workspace_service is not None
    assert coord.resolve_capability("ENG-0003") == "venruk.workspace"


def test_scanner_registry_lists_builtin_plugins() -> None:
    scanners = get_scanner_registry().list_all()
    names = {s.name for s in scanners}
    assert "secrets" in names
    assert "architecture" in names


def test_platform_plugin_registry_audit_trail() -> None:
    plugin_reg = get_platform_plugin_registry()
    plugin_reg.ensure_loaded(builtins_only=True)
    regs = plugin_reg.list_registrations()
    assert len(regs) >= 5
    assert all(r.version for r in regs)


def test_event_spine_router_bus_boundaries() -> None:
    router = get_event_spine_router()
    assert "FaceEventBus" in router.bus_for_kind(EventBusKind.FACE)
    assert "sse" in router.bus_for_kind(EventBusKind.SCAN_SSE)
    assert "event_bus" in router.bus_for_kind(EventBusKind.OUTCOME)


def test_contract_plane_descriptors() -> None:
    descriptors = list_contract_descriptors()
    names = {d.name for d in descriptors}
    assert "IntelligenceSnapshot" in names
    assert "EngCapabilityRecord" in names
    assert "WorkspaceMemorySession" in names
    assert CONTRACT_PLANE_VERSION == "contract_plane/1.0"


def test_eng_capability_descriptor_roundtrip() -> None:
    reg = EngCapabilityRegistry()
    rec = reg.get("ENG-0001")
    desc = EngCapabilityDescriptor(
        eng_id=rec.eng_id,
        name=rec.name,
        layer=rec.layer,
        module=rec.module,
        status=rec.status,
        vpas_doc=rec.vpas_doc,
        dependencies=rec.dependencies,
    )
    restored = EngCapabilityDescriptor.from_dict(desc.to_dict())
    assert restored.eng_id == "ENG-0001"
    assert restored.to_dict()["schema_version"] == ENG_CAPABILITY_SCHEMA_VERSION


def test_workspace_memory_session_contract() -> None:
    session = WorkspaceMemorySession(
        snapshot_id="snap-1",
        repo_id="repo-a",
        tenant_id="default",
        recorded_at="2026-07-05T00:00:00+00:00",
    )
    data = session.to_dict()
    assert data["schema_version"] == WORKSPACE_MEMORY_SCHEMA_VERSION
    assert WorkspaceMemorySession.from_dict(data).snapshot_id == "snap-1"


def test_engineering_memory_workspace_hook(tmp_path: Path) -> None:
    from venruk.platform.engineering_memory_bridge import record_workspace_session
    from venruk.workspace import create_workspace

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')
    ws = create_workspace(root, persist=False, notify_runtime=False)
    session = record_workspace_session(ws, root)
    assert session.snapshot_id == ws.snapshot_id
    sessions_file = root / ".venruk" / "store" / "workspace_sessions.jsonl"
    assert sessions_file.exists()
    assert ws.snapshot_id in sessions_file.read_text()


def test_policy_integration_eng_0011() -> None:
    reg = get_eng_capability_registry()
    binding = policy_capability_binding(reg)
    assert binding["eng_id"] == "ENG-0011"
    assert binding["policy_count"] >= 1
    assert ensure_platform_policies_loaded().count >= 1
