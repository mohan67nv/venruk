"""Sprint 10+ Gen6 — Cluster Runtime (ENG-0717), flag-gated: gen6_cluster_runtime."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from venruk.engineering_os.cluster_runtime import (
    ClusterRuntime,
    ClusterRuntimeError,
    reset_cluster_runtime,
)
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_cluster_runtime()
    yield
    reset_cluster_runtime()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN6_CLUSTER_RUNTIME", "true")
    return FeatureFlagsRuntime()


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen6_cluster_runtime") is False


def test_runtime_disabled_blocks(project_root: Path) -> None:
    runtime = ClusterRuntime(project_root)
    assert runtime.enabled is False
    with pytest.raises(PermissionError):
        runtime.register_node()


def test_register_and_list_nodes(_enabled, project_root: Path) -> None:
    runtime = ClusterRuntime(project_root, flags=_enabled)
    coord = runtime.register_node(role="coordinator", labels={"zone": "us-east"})
    worker = runtime.register_node(role="worker")
    nodes = runtime.list_nodes()
    assert len(nodes) == 2
    roles = {n["role"] for n in nodes}
    assert roles == {"coordinator", "worker"}
    assert coord.node_id.startswith("node-")


def test_heartbeat_updates_status(_enabled, project_root: Path) -> None:
    runtime = ClusterRuntime(project_root, flags=_enabled)
    node = runtime.register_node()
    updated = runtime.heartbeat(node.node_id, status="draining")
    assert updated.status == "draining"
    listed = runtime.list_nodes()
    assert listed[0]["status"] == "draining"


def test_heartbeat_unknown_node_raises(_enabled, project_root: Path) -> None:
    runtime = ClusterRuntime(project_root, flags=_enabled)
    with pytest.raises(ClusterRuntimeError):
        runtime.heartbeat("missing-node")


def test_assign_job_least_loaded(_enabled, project_root: Path) -> None:
    runtime = ClusterRuntime(project_root, flags=_enabled)
    w1 = runtime.register_node(role="worker")
    w2 = runtime.register_node(role="worker")
    a1 = runtime.assign_job("job-1")
    a2 = runtime.assign_job("job-2")
    assert a1["node_id"] in {w1.node_id, w2.node_id}
    assert a2["node_id"] in {w1.node_id, w2.node_id}
    assert a1["node_id"] != a2["node_id"]


def test_assign_job_no_workers_raises(_enabled, project_root: Path) -> None:
    runtime = ClusterRuntime(project_root, flags=_enabled)
    runtime.register_node(role="coordinator")
    with pytest.raises(ClusterRuntimeError):
        runtime.assign_job("job-x")


def test_cluster_health_composes_platform(_enabled, project_root: Path) -> None:
    mock_platform = MagicMock()
    mock_platform.readiness.return_value = (200, {"status": "ok"})
    runtime = ClusterRuntime(project_root, flags=_enabled, platform=mock_platform)
    runtime.register_node(role="coordinator")
    runtime.register_node(role="worker")
    health = runtime.cluster_health()
    assert health["schema"] == "cluster-runtime/1.0"
    assert health["eng_id"] == "ENG-0717"
    assert health["node_count"] == 2
    assert health["platform_ready"] is True


def test_eng0717_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0717")
    assert rec.module == "venruk.engineering_os.cluster_runtime"
    assert rec.status == "partial"
