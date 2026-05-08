"""VS Code extension qualification smoke (MRP-02 / P3-S1)."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
EXTENSION_DIR = REPO_ROOT / "packages/venruk-vscode"


def test_vscode_extension_package_exists() -> None:
    assert (EXTENSION_DIR / "package.json").is_file()
    assert (EXTENSION_DIR / "src/extension.ts").is_file()


def test_vscode_extension_declares_commands() -> None:
    import json

    pkg = json.loads((EXTENSION_DIR / "package.json").read_text(encoding="utf-8"))
    commands = {c["command"] for c in pkg.get("contributes", {}).get("commands", [])}
    assert "venruk.openDashboard" in commands
    assert "venruk.explainFinding" in commands
    assert "venruk.searchWorkspace" in commands


def test_vscode_extension_uses_mcp_tools() -> None:
    source = (EXTENSION_DIR / "src/extension.ts").read_text(encoding="utf-8")
    assert "invokeMcpTool" in source
    assert "venruk_workspace" in source or "venruk_reachability" in source
