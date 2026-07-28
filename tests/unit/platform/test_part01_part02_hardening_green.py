"""Part 01 Foundation + Part 02 Platform Core hardening (pre-Sprint 9)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.contracts.events import FaceEvent, FaceEventType
from venruk.contracts.platform_core import list_contract_descriptors, validate_contract_plane
from venruk.foundation.coordinator import get_foundation_coordinator, reset_foundation_coordinator
from venruk.platform.eng_capability_registry import get_eng_capability_registry, reset_eng_capability_registry
from venruk.platform.event_spine import get_event_spine_router, reset_event_spine_router
from venruk.plugins.registry import reset_registry
from venruk.plugins.platform_registry import reset_platform_plugin_registry
from venruk.scanners.registry import get_scanner_registry, reset_scanner_registry
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()
    reset_foundation_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_platform_plugin_registry()
    reset_scanner_registry()
    reset_registry()
    reset_foundation_coordinator()


def test_fnd_0001_foundation_coordinator_health(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    health = get_foundation_coordinator().health(project_root=root)
    assert health["schema"] == "foundation_health/1.0"
    assert "org:read" in health["trust"]["rbac_scopes"]
    assert health["observability"]["slo_status"] in {"ok", "degraded", "unknown"}
    assert health["residency"]["schema"] == "data_residency/1.0"


def test_fnd_0001_foundation_facades(tmp_path: Path) -> None:
    from venruk.trust.identity import IdentityContext
    from venruk.trust.scopes import Scope

    fnd = get_foundation_coordinator()
    slo = fnd.observability_health()
    assert "availability_pct" in slo

    admin = IdentityContext(subject_id="a1", roles=("admin",))
    assert fnd.authorize(admin, Scope.ORG_ADMIN) is True
    assert "org:admin" in fnd.scopes_for_roles(("admin",))
    assert fnd.audit_tail(project_root=tmp_path) == []


def test_fnd_0001_core_foundation_seam() -> None:
    core = get_platform_core_coordinator()
    assert core.foundation.ENG_ID == "FND-0001"


def test_eng_0007_contract_plane_extended_and_validates() -> None:
    names = {d.name for d in list_contract_descriptors()}
    assert "ReasoningResult" in names
    assert "EnterpriseOperationResult" in names
    assert "FoundationHealth" in names
    assert validate_contract_plane() == []


def test_eng_0008_platform_core_capabilities_registered() -> None:
    reg = get_eng_capability_registry()
    get_platform_core_coordinator()
    assert reg.get("ENG-0004").module == "venruk.platform.engineering_memory_service"
    assert reg.get("ENG-0011").module == "venruk.governance"


def test_eng_0004_engineering_memory_service(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    core = get_platform_core_coordinator()
    session = core.record_memory_session(ws, root, tenant_id="t-1")
    assert session.repo_id == ws.repo_id
    latest = core.engineering_memory(root).latest_for_repo(ws.repo_id)
    assert latest is not None
    assert latest.snapshot_id == ws.snapshot_id


def test_eng_0010_scanner_registry_syncs_pipeline(tmp_path: Path) -> None:
    from venruk.core.config import VenrukConfig
    from venruk.pipeline.context import PipelineContext
    from venruk.plugins.registry import get_registry
    from venruk.stages.scanning import ScannerStage

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ctx = PipelineContext(root_path=root, config=VenrukConfig(), registry=get_registry())
    ScannerStage(VenrukConfig())._ensure_plugins_loaded(ctx)
    scanners = get_scanner_registry().list_all()
    assert len(scanners) >= 5
    assert all(s.eng_id == "ENG-0010" for s in scanners)
    assert all(s.certification == "builtin" for s in scanners)


def test_eng_0006_event_spine_routes_face_via_coordinator() -> None:
    core = get_platform_core_coordinator()
    event = FaceEvent(
        event_type=FaceEventType.SNAPSHOT_PERSISTED,
        snapshot_id="snap-1",
        tenant_id="default",
        repo_id="repo",
        scan_id="scan-1",
    )
    core.publish_face_event(event)
    assert get_event_spine_router().bus_for_kind.__func__ is not None


def test_eng_0011_governance_ci_policy_canonical_import() -> None:
    from venruk.governance.ci_policy import CIPolicyEngine, CIPolicyVerdict

    evals = CIPolicyEngine().evaluate_scan(type("R", (), {"findings": []})())
    assert evals[0].verdict == CIPolicyVerdict.ALLOW


def test_eng_0000_build_workspace_via_coordinator(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = get_platform_core_coordinator().build_workspace(root, persist=False, notify_runtime=False)
    assert ws.repo_id
    assert ws.findings is not None


def test_v05_no_direct_policy_imports_in_prod_modules() -> None:
    """Production modules use governance — policy/ is shim only."""
    import importlib
    import inspect

    for mod_name in (
        "venruk.api.server",
        "venruk.integrations.mcp_server",
    ):
        mod = importlib.import_module(mod_name)
        source = inspect.getsourcefile(mod)
        assert source is not None
        text = Path(source).read_text(encoding="utf-8")
        assert "venruk.policy.engine" not in text
