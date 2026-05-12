"""Dashboard CLI — port flag on default command."""
from __future__ import annotations

from unittest.mock import patch

from typer.testing import CliRunner

from venruk.cli.commands.dashboard import app


def test_dashboard_help_lists_port_on_default_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--port" in result.stdout
    assert "-p" in result.stdout


def test_dashboard_default_command_passes_custom_port() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._run_dashboard") as run:
        result = runner.invoke(app, ["--port", "8002"])
    assert result.exit_code == 0
    run.assert_called_once_with("127.0.0.1", 8002)


def test_dashboard_start_subcommand_passes_custom_port() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._run_dashboard") as run:
        result = runner.invoke(app, ["start", "-p", "9000"])
    assert result.exit_code == 0
    run.assert_called_once_with("127.0.0.1", 9000)


def test_dashboard_exits_when_port_in_use() -> None:
    runner = CliRunner()
    with patch("venruk.cli.commands.dashboard._port_in_use", return_value=True):
        result = runner.invoke(app, ["--port", "8000"])
    assert result.exit_code == 1
    assert "already in use" in result.stdout
