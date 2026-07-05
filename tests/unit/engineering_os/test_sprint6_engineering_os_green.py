"""Sprint 6 — Engineering Operating System (ENG-0700…0714)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.app.job_orchestrator import get_job_orchestrator, reset_job_orchestrator
from venruk.contracts.events import FaceEvent, FaceEventType
from venruk.engineering_os.coordinator import get_engineering_os_coordinator, reset_engineering_os_coordinator
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.event_spine import reset_event_spine_router
from venruk.platform.outcome_contracts import OutcomeEvent


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_job_orchestrator()
    reset_engineering_os_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_job_orchestrator()
    reset_engineering_os_coordinator()


def test_eng_0700_coordinator_health_and_startup(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    coord = get_engineering_os_coordinator(project_root=root)
    startup = coord.startup()
    assert startup["started"] is True
    health = coord.health()
    assert health["liveness"]["status"] == "ok"
    assert "scan.run" in health["commands"]
    assert len(health["event_routes"]) == 3


def test_eng_0712_command_bus_scan_run(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n")

    coord = get_engineering_os_coordinator(project_root=root)
    result = coord.dispatch("scan.run", payload={"repo_id": "main"}, tenant_id="t-1")
    assert result.status == "succeeded"
    assert result.audit_id.startswith("oscmd-")
    assert "scan_id" in result.result


def test_eng_0712_workspace_build_via_command_bus(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    result = get_engineering_os_coordinator(project_root=root).dispatch(
        "workspace.build",
        payload={"project_root": str(root), "persist": False},
    )
    assert result.status == "succeeded"
    assert result.result["job_type"] == "workspace.build"


def test_eng_0710_capability_runtime_invokes_job_engine(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    result = get_engineering_os_coordinator(project_root=root).invoke_capability(
        "ENG-0704",
        project_root=str(root),
    )
    assert result.eng_id == "ENG-0704"
    assert result.status == "executed"
    assert result.result["job"]["job_type"] == "workspace.build"


def test_eng_0713_os_event_router_unifies_buses() -> None:
    coord = get_engineering_os_coordinator()
    face = FaceEvent(
        event_type=FaceEventType.SNAPSHOT_PERSISTED,
        snapshot_id="snap-1",
        tenant_id="default",
        repo_id="repo",
        scan_id="scan-1",
    )
    routed = coord.route_face_event(face)
    assert routed["bus"] == "face"
    assert coord.event_router.route_count >= 1
    assert len(coord.event_router.unified_buses()) == 3

    outcome = OutcomeEvent(
        organization_id="org-1",
        recommendation_id="rec-1",
        recommendation_title="Fix SQLi",
        outcome_type="deferred",
        source="test",
    )
    coord.route_outcome_event(outcome)
    assert coord.event_router.route_count == 2


def test_eng_0714_feature_flags_gate_evolution_paths() -> None:
    flags = FeatureFlagsRuntime()
    assert flags.is_enabled("intelligence_evolution") is False
    with pytest.raises(PermissionError):
        flags.assert_path_allowed("venruk.intelligence.evolution.genome")

    os.environ["VENRUK_FF_INTELLIGENCE_EVOLUTION"] = "true"
    os.environ["VENRUK_FF_GEN6_EXPERIMENTAL"] = "true"
    try:
        assert flags.is_enabled("intelligence_evolution") is True
        flags.assert_path_allowed("venruk.intelligence.evolution.genome")
    finally:
        os.environ.pop("VENRUK_FF_INTELLIGENCE_EVOLUTION", None)
        os.environ.pop("VENRUK_FF_GEN6_EXPERIMENTAL", None)


def test_eng_0705_agent_runtime_requires_flag_and_approval(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    os.environ["VENRUK_FF_AUTONOMOUS_EXECUTION"] = "true"
    try:
        result = get_engineering_os_coordinator(project_root=root).dispatch(
            "agent.propose",
            payload={
                "action_type": "scan_schedule",
                "description": "Schedule nightly scan",
                "evidence_refs": ["findings.f-001"],
            },
        )
        assert result.status == "succeeded"
        assert result.result["requires_approval"] is True
    finally:
        os.environ.pop("VENRUK_FF_AUTONOMOUS_EXECUTION", None)


def test_platform_core_operate_delegates(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    core = get_platform_core_coordinator()
    result = core.operate(
        "workspace.build",
        payload={"project_root": str(root)},
        project_root=root,
    )
    assert result.version == "command-result/1.0"
    assert result.status == "succeeded"


def test_v1_os_command_and_capability_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    health = client.get("/v1/api/os/health", headers={"X-Venruk-Tier": "team"})
    assert health.status_code == 200
    assert "commands" in health.json()

    cmd = client.post(
        "/v1/api/os/commands",
        json={"command": "workspace.build", "payload": {"project_root": str(root)}},
        headers={"X-Venruk-Tier": "team"},
    )
    assert cmd.status_code == 200
    assert cmd.json()["command_result"]["status"] == "succeeded"

    cap = client.post(
        "/v1/api/os/capabilities/ENG-0704/invoke",
        json={"project_root": str(root)},
        headers={"X-Venruk-Tier": "team"},
    )
    assert cap.status_code == 200
    assert cap.json()["capability_result"]["eng_id"] == "ENG-0704"
