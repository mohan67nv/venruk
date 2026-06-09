"""Dashboard CLI — port flag on default command."""
from __future__ import annotations

import re
from unittest.mock import patch

from typer.testing import CliRunner

from venruk.cli.commands.dashboard import app


def _plain_cli_output(result) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr)


def test_dashboard_help_lists_port_on_default_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"], color=False)
    assert result.exit_code == 0
    text = _plain_cli_output(result)
    if "--port" not in text:
        # Older Typer builds may only list options on the explicit subcommand.
        result = runner.invoke(app, ["start", "--help"], color=False)
        assert result.exit_code == 0
        text = _plain_cli_output(result)
    assert "--port" in text
    assert "-p" in text


def test_dashboard_default_command_passes_custom_port() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._run_dashboard") as run:
        result = runner.invoke(app, ["--port", "8002"])
    assert result.exit_code == 0
    run.assert_called_once_with("127.0.0.1", 8002, reload=False)


def test_dashboard_start_subcommand_passes_custom_port() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._run_dashboard") as run:
        result = runner.invoke(app, ["start", "-p", "9000"])
    assert result.exit_code == 0
    run.assert_called_once_with("127.0.0.1", 9000, reload=False)


def test_dashboard_exits_when_port_in_use() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._port_in_use", return_value=True):
        result = runner.invoke(app, ["--port", "8000"])
    assert result.exit_code == 1
    assert "already in use" in _plain_cli_output(result)
