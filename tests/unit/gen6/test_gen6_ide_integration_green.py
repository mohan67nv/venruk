"""Sprint 10+ Gen6 — IDE Integration (ENG-0409), flag-gated: gen6_ide_integration."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.integrations.ide_integration import (
    IDEAction,
    IDEIntegrationError,
    IDEIntegrationRuntime,
    reset_ide_integration_runtime,
)
from venruk.workspace.ide import IDEClient


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_ide_integration_runtime()
    yield
    reset_ide_integration_runtime()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN6_IDE_INTEGRATION", "true")
    return FeatureFlagsRuntime()


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen6_ide_integration") is False


def test_runtime_disabled_blocks_all_actions(project_root: Path) -> None:
    runtime = IDEIntegrationRuntime(project_root)
    assert runtime.enabled is False
    with pytest.raises(PermissionError):
        runtime.workspace_payload(IDEClient.VSCODE)
    with pytest.raises(PermissionError):
        runtime.dispatch(IDEAction.TOOLS, IDEClient.JETBRAINS)


def test_supported_clients_and_catalog(_enabled, project_root: Path) -> None:
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    clients = runtime.supported_clients()
    assert clients == ["cursor", "jetbrains", "vscode"]
    actions = {a["action"] for a in runtime.action_catalog()}
    assert actions == {"workspace", "diagnostics", "explain", "copilot", "tools"}


def test_unsupported_client_rejected(_enabled, project_root: Path) -> None:
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    with pytest.raises(IDEIntegrationError):
        runtime.diagnostics(IDEClient.CLI)


@patch("venruk.workspace.ide.render_for_ide")
def test_workspace_payload_vscode(mock_render, _enabled, project_root: Path) -> None:
    mock_render.return_value = {
        "client": "vscode",
        "schema_version": "scan-report/1.0",
        "summary": {"score": 80},
        "diagnostics": [{"source": "venruk", "widget": "critical"}],
    }
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.workspace_payload(IDEClient.VSCODE)
    assert result["schema"] == "ide-integration/1.0"
    assert result["client"] == "vscode"
    assert result["eng_id"] == "ENG-0409"
    assert result["payload"]["summary"]["score"] == 80
    mock_render.assert_called_once()


@patch("venruk.workspace.ide.render_for_ide")
def test_workspace_payload_jetbrains_shape(mock_render, _enabled, project_root: Path) -> None:
    mock_render.return_value = {"diagnostics": [], "summary": {}}
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.workspace_payload("jetbrains")
    assert result["intellij"]["tool_window"] == "Venruk"
    assert "navigation_scheme" in result["intellij"]


@patch("venruk.workspace.ide.render_for_ide")
def test_diagnostics_count(mock_render, _enabled, project_root: Path) -> None:
    mock_render.return_value = {
        "diagnostics": [{"a": 1}, {"b": 2}],
        "summary": {},
    }
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.diagnostics(IDEClient.CURSOR)
    assert result["mcp_compatible"] is True
    assert result["payload"]["diagnostic_count"] == 2


@patch("venruk.integrations.jetbrains.mcp_bridge.JetBrainsMCPBridge")
def test_explain_finding_jetbrains(mock_bridge_cls, _enabled, project_root: Path) -> None:
    mock_bridge_cls.return_value.explain_finding.return_value = {"answer": "fix it"}
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.explain_finding(IDEClient.JETBRAINS, "SEC-001")
    assert result["payload"]["finding_id"] == "SEC-001"
    assert result["payload"]["explanation"]["answer"] == "fix it"


@patch("venruk.integrations.mcp_server.invoke_tool")
def test_explain_finding_vscode(mock_invoke, _enabled, project_root: Path) -> None:
    mock_invoke.return_value = {"workspace": "loaded"}
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.explain_finding(IDEClient.VSCODE, "SEC-002", query="why?")
    mock_invoke.assert_called_once()
    assert result["payload"]["explanation"]["workspace"] == "loaded"


@patch("venruk.copilot.integrations.ide.ask_via_ide")
def test_copilot_ask(mock_ask, _enabled, project_root: Path) -> None:
    mock_ask.return_value = {"type": "venruk.copilot.response", "markdown": "ok"}
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.copilot_ask(IDEClient.VSCODE, "what risks?")
    assert result["payload"]["response"]["type"] == "venruk.copilot.response"


@patch("venruk.integrations.mcp_server.mcp_tool_catalog")
def test_list_tools(mock_catalog, _enabled, project_root: Path) -> None:
    mock_catalog.return_value = [{"name": "venruk_latest_scan"}, {"name": "venruk_health"}]
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    result = runtime.list_tools(IDEClient.JETBRAINS)
    assert result["payload"]["tool_count"] == 2


def test_dispatch_routes_workspace(_enabled, project_root: Path) -> None:
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    with patch.object(runtime, "workspace_payload", return_value={"ok": True}) as mock_ws:
        out = runtime.dispatch(IDEAction.WORKSPACE, IDEClient.VSCODE, persona="repo")
    assert out == {"ok": True}
    mock_ws.assert_called_once_with(IDEClient.VSCODE, persona="repo")


def test_explain_requires_finding_id(_enabled, project_root: Path) -> None:
    runtime = IDEIntegrationRuntime(project_root, flags=_enabled)
    with pytest.raises(IDEIntegrationError):
        runtime.explain_finding(IDEClient.VSCODE, "  ")


def test_eng0409_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0409")
    assert rec.module == "venruk.integrations.ide_integration"
    assert rec.status == "partial"
