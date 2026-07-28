"""ENG-0409 — IDE Integration (Gen6, flag-gated: gen6_ide_integration).

Unified IDE adapter runtime for VS Code, JetBrains, and Cursor. Composes
existing presentation surfaces (workspace IDE render, JetBrains findings client,
MCP bridge, copilot IDE object) behind a single dispatch contract — no
IDE-specific intelligence or reasoning.

Gated behind ``gen6_ide_integration`` (default OFF): all dispatch paths raise
``PermissionError`` when disabled, so no Gen6 IDE path runs in production
without explicit opt-in.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from venruk.workspace.ide import IDEClient

IDE_INTEGRATION_VERSION = "ide-integration/1.0"
_FLAG = "gen6_ide_integration"

_SUPPORTED = frozenset({IDEClient.VSCODE, IDEClient.JETBRAINS, IDEClient.CURSOR})


class IDEAction(str, Enum):
    WORKSPACE = "workspace"
    DIAGNOSTICS = "diagnostics"
    EXPLAIN = "explain"
    COPILOT = "copilot"
    TOOLS = "tools"


class IDEIntegrationError(Exception):
    """Raised on unsupported client, action, or invalid parameters."""


@dataclass(frozen=True)
class IDEActionSpec:
    action: IDEAction
    description: str
    clients: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action.value,
            "description": self.description,
            "clients": list(self.clients),
            "sdk_version": IDE_INTEGRATION_VERSION,
        }


_ACTIONS: tuple[IDEActionSpec, ...] = (
    IDEActionSpec(
        IDEAction.WORKSPACE,
        "Full workspace payload (ScanReport + View DTO + diagnostics)",
        ("vscode", "jetbrains", "cursor"),
    ),
    IDEActionSpec(
        IDEAction.DIAGNOSTICS,
        "Editor diagnostics derived from persona view widgets",
        ("vscode", "jetbrains", "cursor"),
    ),
    IDEActionSpec(
        IDEAction.EXPLAIN,
        "Explain a finding via MCP / copilot (JetBrains parity with VS Code)",
        ("vscode", "jetbrains", "cursor"),
    ),
    IDEActionSpec(
        IDEAction.COPILOT,
        "Structured copilot response for IDE chat panels",
        ("vscode", "jetbrains", "cursor"),
    ),
    IDEActionSpec(
        IDEAction.TOOLS,
        "MCP tool catalog available to IDE extensions",
        ("vscode", "jetbrains", "cursor"),
    ),
)


def _resolve_client(client: IDEClient | str) -> IDEClient:
    target = client if isinstance(client, IDEClient) else IDEClient(str(client).lower())
    if target not in _SUPPORTED:
        raise IDEIntegrationError(
            f"unsupported IDE client '{target.value}' — Gen6 supports vscode, jetbrains, cursor"
        )
    return target


def _shape_for_client(client: IDEClient, payload: dict[str, Any]) -> dict[str, Any]:
    """Apply client-specific envelope without altering engineering facts."""
    base: dict[str, Any] = {
        "schema": IDE_INTEGRATION_VERSION,
        "client": client.value,
        "eng_id": "ENG-0409",
        "payload": payload,
    }
    if client == IDEClient.JETBRAINS:
        base["intellij"] = {
            "tool_window": "Venruk",
            "navigation_scheme": "jetbrains://idea/navigate/reference",
        }
    elif client == IDEClient.CURSOR:
        base["mcp_compatible"] = True
    return base


class IDEIntegrationRuntime:
    """ENG-0409 — unified IDE integration dispatch."""

    ENG_ID = "ENG-0409"

    def __init__(
        self,
        project_root: Path | str,
        *,
        flags: Any | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        if flags is None:
            from venruk.engineering_os.feature_flags import FeatureFlagsRuntime

            flags = FeatureFlagsRuntime()
        self._flags = flags

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)

    def _guard(self) -> None:
        if not self.enabled:
            raise PermissionError(
                f"Feature flag '{_FLAG}' is disabled — IDE Integration unavailable"
            )

    def supported_clients(self) -> list[str]:
        return [c.value for c in sorted(_SUPPORTED, key=lambda x: x.value)]

    def action_catalog(self) -> list[dict[str, Any]]:
        return [spec.to_dict() for spec in _ACTIONS]

    def workspace_payload(
        self,
        client: IDEClient | str,
        *,
        persona: str = "repo",
    ) -> dict[str, Any]:
        self._guard()
        target = _resolve_client(client)
        from venruk.workspace.ide import render_for_ide

        raw = render_for_ide(self._root, target, persona=persona)
        if not isinstance(raw, dict):
            raise IDEIntegrationError("workspace render did not return a dict payload")
        return _shape_for_client(target, raw)

    def diagnostics(self, client: IDEClient | str) -> dict[str, Any]:
        self._guard()
        target = _resolve_client(client)
        payload = self.workspace_payload(target)
        diagnostics = payload["payload"].get("diagnostics", [])
        return _shape_for_client(
            target,
            {
                "diagnostic_count": len(diagnostics),
                "diagnostics": diagnostics,
            },
        )

    def explain_finding(
        self,
        client: IDEClient | str,
        finding_id: str,
        *,
        query: str = "",
    ) -> dict[str, Any]:
        self._guard()
        target = _resolve_client(client)
        if not finding_id.strip():
            raise IDEIntegrationError("finding_id is required")

        if target == IDEClient.JETBRAINS:
            from venruk.integrations.jetbrains.mcp_bridge import JetBrainsMCPBridge

            result = JetBrainsMCPBridge(self._root).explain_finding(finding_id, query=query)
        else:
            from venruk.integrations.mcp_server import invoke_tool

            prompt = query or f"Explain finding {finding_id} and suggest remediation."
            result = invoke_tool(
                "venruk_workspace",
                {"project_root": str(self._root), "query": prompt},
            )
        return _shape_for_client(target, {"finding_id": finding_id, "explanation": result})

    def copilot_ask(
        self,
        client: IDEClient | str,
        query: str,
        *,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        self._guard()
        target = _resolve_client(client)
        if not query.strip():
            raise IDEIntegrationError("query is required")

        from venruk.copilot.integrations.ide import ask_via_ide

        result = ask_via_ide(query, str(self._root), session_id=session_id)
        return _shape_for_client(target, {"query": query, "response": result})

    def list_tools(self, client: IDEClient | str) -> dict[str, Any]:
        self._guard()
        target = _resolve_client(client)
        from venruk.integrations.mcp_server import mcp_tool_catalog

        tools = mcp_tool_catalog()
        return _shape_for_client(target, {"tool_count": len(tools), "tools": tools})

    def dispatch(
        self,
        action: IDEAction | str,
        client: IDEClient | str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Route a named IDE action through the unified contract."""
        self._guard()
        act = action if isinstance(action, IDEAction) else IDEAction(str(action).lower())
        if act == IDEAction.WORKSPACE:
            return self.workspace_payload(client, persona=kwargs.get("persona", "repo"))
        if act == IDEAction.DIAGNOSTICS:
            return self.diagnostics(client)
        if act == IDEAction.EXPLAIN:
            return self.explain_finding(
                client,
                str(kwargs.get("finding_id", "")),
                query=str(kwargs.get("query", "")),
            )
        if act == IDEAction.COPILOT:
            return self.copilot_ask(
                client,
                str(kwargs.get("query", "")),
                session_id=kwargs.get("session_id"),
            )
        if act == IDEAction.TOOLS:
            return self.list_tools(client)
        raise IDEIntegrationError(f"unknown IDE action: {act.value}")


_runtime: IDEIntegrationRuntime | None = None


def get_ide_integration_runtime(project_root: Path | str = ".") -> IDEIntegrationRuntime:
    global _runtime
    if _runtime is None or _runtime._root != Path(project_root).resolve():
        _runtime = IDEIntegrationRuntime(project_root)
    return _runtime


def reset_ide_integration_runtime() -> None:
    global _runtime
    _runtime = None
