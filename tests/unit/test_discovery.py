"""Tests for the discovery engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.discovery import discover_project


class TestDiscovery:
    """Test project discovery and language/framework detection."""

    def test_discover_python_project(self, tmp_project: Path) -> None:
        manifest = discover_project(tmp_project)
        assert "python" in manifest.languages
        assert manifest.file_count > 0
        assert manifest.line_count > 0

    def test_primary_language(self, tmp_project: Path) -> None:
        manifest = discover_project(tmp_project)
        assert manifest.primary_language == "python"

    def test_detects_package_manager(self, tmp_project: Path) -> None:
        manifest = discover_project(tmp_project)
        # requirements.txt should detect pip
        assert any("pip" in pm for pm in manifest.package_managers)

    def test_detects_config_files(self, tmp_project: Path) -> None:
        manifest = discover_project(tmp_project)
        assert len(manifest.config_files) > 0

    def test_excludes_directories(self, tmp_project: Path) -> None:
        # Create a node_modules directory
        nm = tmp_project / "node_modules" / "package"
        nm.mkdir(parents=True)
        (nm / "index.js").write_text("console.log('hello');")

        manifest = discover_project(tmp_project)
        assert not any("node_modules" in f for f in manifest.source_files)

    def test_empty_project(self, tmp_path: Path) -> None:
        manifest = discover_project(tmp_path)
        assert manifest.file_count == 0
        assert manifest.primary_language is None

    def test_js_project(self, tmp_path: Path) -> None:
        (tmp_path / "app.js").write_text("const x = 1;\n")
        (tmp_path / "package.json").write_text('{"dependencies": {"react": "^18.0.0"}}')

        manifest = discover_project(tmp_path)
        assert "javascript" in manifest.languages
        assert "react" in manifest.frameworks
