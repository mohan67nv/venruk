"""Tests for the plugin registry and loader."""

from __future__ import annotations

from typing import Any

import pytest

from codecto.core.exceptions import PluginError
from codecto.core.models import Finding, ScanContext
from codecto.plugins.base import BaseScannerPlugin, ScannerPlugin
from codecto.plugins.registry import PluginRegistry


class MockScanner(BaseScannerPlugin):
    """A mock scanner for testing."""

    _name = "mock"
    _version = "1.0.0"
    _description = "Mock scanner for testing"
    _categories = ["security"]
    _supported_languages = ["python"]

    def scan(self, context: ScanContext) -> list[Finding]:
        return []


class MockQualityScanner(BaseScannerPlugin):
    """A mock quality scanner for testing."""

    _name = "mock-quality"
    _version = "1.0.0"
    _description = "Mock quality scanner"
    _categories = ["quality"]
    _supported_languages = ["*"]

    def scan(self, context: ScanContext) -> list[Finding]:
        return []


class TestPluginRegistry:
    """Test plugin registration and discovery."""

    def test_register_plugin(self, clean_registry: PluginRegistry) -> None:
        scanner = MockScanner()
        clean_registry.register(scanner)
        assert "mock" in clean_registry
        assert clean_registry.count == 1

    def test_get_plugin(self, clean_registry: PluginRegistry) -> None:
        scanner = MockScanner()
        clean_registry.register(scanner)
        result = clean_registry.get("mock")
        assert result.name == "mock"

    def test_get_nonexistent_raises(self, clean_registry: PluginRegistry) -> None:
        with pytest.raises(PluginError, match="not found"):
            clean_registry.get("nonexistent")

    def test_get_by_language(self, clean_registry: PluginRegistry) -> None:
        clean_registry.register(MockScanner())
        clean_registry.register(MockQualityScanner())

        python_plugins = clean_registry.get_by_language("python")
        assert len(python_plugins) == 2  # Mock supports Python, MockQuality supports *

        go_plugins = clean_registry.get_by_language("go")
        assert len(go_plugins) == 1  # Only MockQuality (supports *)

    def test_get_by_category(self, clean_registry: PluginRegistry) -> None:
        clean_registry.register(MockScanner())
        clean_registry.register(MockQualityScanner())

        security = clean_registry.get_by_category("security")
        assert len(security) == 1

        quality = clean_registry.get_by_category("quality")
        assert len(quality) == 1

    def test_get_many(self, clean_registry: PluginRegistry) -> None:
        clean_registry.register(MockScanner())
        clean_registry.register(MockQualityScanner())

        plugins = clean_registry.get_many(["mock", "mock-quality"])
        assert len(plugins) == 2

    def test_plugin_names(self, clean_registry: PluginRegistry) -> None:
        clean_registry.register(MockScanner())
        clean_registry.register(MockQualityScanner())
        assert clean_registry.plugin_names == ["mock", "mock-quality"]


class TestScannerPlugin:
    """Test that plugins implement the protocol correctly."""

    def test_base_scanner_implements_protocol(self) -> None:
        scanner = MockScanner()
        assert isinstance(scanner, ScannerPlugin)

    def test_base_scanner_properties(self) -> None:
        scanner = MockScanner()
        assert scanner.name == "mock"
        assert scanner.version == "1.0.0"
        assert scanner.description == "Mock scanner for testing"
        assert scanner.categories == ["security"]
        assert scanner.supported_languages == ["python"]

    def test_configure_stores_config(self) -> None:
        scanner = MockScanner()
        scanner.configure({"threshold": 10})
        assert scanner._config == {"threshold": 10}

    def test_repr(self) -> None:
        scanner = MockScanner()
        assert "MockScanner" in repr(scanner)
        assert "mock" in repr(scanner)
