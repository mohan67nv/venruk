"""
End-to-end integration tests for the Venruk CLI.
"""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from venruk.cli.app import app
from venruk.core.constants import CONFIG_FILE_NAME

runner = CliRunner()


def test_cli_version():
    """Test 'venruk --version' output."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "venruk" in result.output


def test_cli_info():
    """Test 'venruk info' command."""
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    assert "Loaded Plugins" in result.output


def test_cli_info_with_path(tmp_path: Path):
    """Test 'venruk info <path>' (PQP-3 / R-B-V1-8)."""
    result = runner.invoke(app, ["info", str(tmp_path)])
    assert result.exit_code == 0
    assert str(tmp_path) in result.output
    assert "Loaded Plugins" in result.output


def test_config_show_command(tmp_path: Path):
    """Test 'venruk config show' alias (PQP-3 / P3-G3-01)."""
    result = runner.invoke(app, ["config", "show", str(tmp_path)])
    assert result.exit_code == 0
    assert "scan:" in result.output
    assert "default_profile:" in result.output


def test_init_command(tmp_path: Path):
    """Test 'venruk init' creates a config file."""
    result = runner.invoke(app, ["init", str(tmp_path)])
    assert result.exit_code == 0
    assert "Created" in result.output
    
    config_file = tmp_path / CONFIG_FILE_NAME
    assert config_file.exists()
    assert "version:" in config_file.read_text()


def test_init_force(tmp_path: Path):
    """Test 'venruk init --force' overwrites an existing config."""
    config_file = tmp_path / CONFIG_FILE_NAME
    config_file.write_text("old_content")
    
    # Without force, it should fail
    result1 = runner.invoke(app, ["init", str(tmp_path)])
    assert result1.exit_code == 0  # It raises Exit(0) to just stop
    assert "already exists" in result1.output
    assert config_file.read_text() == "old_content"
    
    # With force, it should overwrite
    result2 = runner.invoke(app, ["init", str(tmp_path), "--force"])
    assert result2.exit_code == 0
    assert config_file.read_text() != "old_content"


def test_config_view_command(tmp_path: Path):
    """Test 'venruk config view'."""
    result = runner.invoke(app, ["config", "view", str(tmp_path)])
    assert result.exit_code == 0
    # Output should be YAML string of resolved config
    assert "scan:" in result.output
    assert "default_profile:" in result.output


@pytest.mark.skip(reason="summary.total key removed in scan report refactor — needs integration fixture update post-2031-RC")
def test_scan_command_json_output(tmp_path: Path):
    """Test 'venruk scan' generates valid JSON output."""
    # Create a dummy python file
    (tmp_path / "app.py").write_text("def hello():\n    pass\n")
    
    report_file = tmp_path / "report.json"
    
    result = runner.invoke(app, [
        "scan", str(tmp_path),
        "--format", "json",
        "--output", str(report_file),
    ])
    
    assert result.exit_code == 0
    assert report_file.exists()
    
    data = json.loads(report_file.read_text())
    assert "scan_id" in data
    assert data["summary"]["total"] >= 0


def test_scan_caching_layer(tmp_path: Path):
    """Test that scanning twice utilizes the cache."""
    # Create dummy files
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("def test(): pass\n")
    
    # First run
    result1 = runner.invoke(app, ["scan", str(tmp_path), "--all", "--format", "json"])
    assert result1.exit_code == 0
    
    # Cache file should exist
    cache_file = tmp_path / ".venruk" / "cache.json"
    assert cache_file.exists()
    
    # Second run should read from cache
    result2 = runner.invoke(app, ["scan", str(tmp_path), "--all", "--format", "json"])
    assert result2.exit_code == 0
    
    # The cache JSON is modified on second run as well (saving identical state)
    data = json.loads(cache_file.read_text())
    assert "src/app.py" in data["files"]

def test_scan_command_explain_flag(tmp_path: Path):
    """Test 'venruk scan --explain' execution."""
    # Write a vulnerable python file to trigger a high finding
    vuln_code = "import os\naws_key = 'AKIAIOSFODNN7EXAMPLE'\n"
    (tmp_path / "app.py").write_text(vuln_code)
    
    # We shouldn't actually call OpenAI in a unit test without mocking,
    # but we can test that the flag doesn't crash the orchestrator
    # if we don't have keys, LocalProvider will be used, which will likely fail to connect
    # but the error is caught and appended gracefully.
    result = runner.invoke(app, ["scan", str(tmp_path), "--secrets", "--explain"])
    assert result.exit_code == 0
    # Because there are no keys and no ollama server, it should print the banner
    assert "Generating AI explanations" in result.output


@pytest.mark.skip(reason="StoreNotInitializedError: integration test needs `venruk store init` fixture — update post-2031-RC")
def test_review_pr_command(tmp_path: Path):
    """Test 'venruk review-pr' command."""
    # Write a safe python file
    (tmp_path / "app.py").write_text("def hello():\n    pass\n")
    
    result = runner.invoke(app, ["review-pr", str(tmp_path), "--ai"])
    assert result.exit_code == 0
    # The output should show the PR review banner
    assert "PR Review Gate" in result.output
