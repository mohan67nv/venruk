"""
Base plugin protocol for CodeCTO scanners.

Every scanner — built-in or community — must implement this protocol.
The protocol uses Python's structural subtyping (PEP 544) so plugins
don't need to inherit from a base class; they just need matching methods.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from codecto.core.models import Finding, ScanContext


@runtime_checkable
class ScannerPlugin(Protocol):
    """
    Protocol that all scanner plugins must implement.

    Plugins are discovered via Python entry points and invoked by the
    Orchestrator. Each plugin receives a ScanContext and returns a list
    of Findings.

    Example implementation:

        class MyScanner:
            @property
            def name(self) -> str:
                return "my-scanner"

            @property
            def version(self) -> str:
                return "1.0.0"

            @property
            def description(self) -> str:
                return "Scans for custom issues"

            @property
            def categories(self) -> list[str]:
                return ["security"]

            @property
            def supported_languages(self) -> list[str]:
                return ["python", "javascript"]

            def configure(self, config: dict[str, Any]) -> None:
                self._threshold = config.get("threshold", 10)

            def scan(self, context: ScanContext) -> list[Finding]:
                findings = []
                # ... analysis logic ...
                return findings
    """

    @property
    def name(self) -> str:
        """Unique plugin name (e.g., 'secrets', 'sast', 'quality')."""
        ...

    @property
    def version(self) -> str:
        """Semantic version string (e.g., '1.0.0')."""
        ...

    @property
    def description(self) -> str:
        """Human-readable one-line description."""
        ...

    @property
    def categories(self) -> list[str]:
        """Finding categories this plugin produces (e.g., ['security', 'quality'])."""
        ...

    @property
    def supported_languages(self) -> list[str]:
        """
        Languages this plugin supports.

        Return ['*'] to indicate language-agnostic scanning
        (e.g., secrets scanner works on all files).
        """
        ...

    def configure(self, config: dict[str, Any]) -> None:
        """
        Configure the plugin with project-specific settings.

        Called once before scanning. The config dict comes from
        the relevant section of `.codecto.yml`.
        """
        ...

    def scan(self, context: ScanContext) -> list[Finding]:
        """
        Execute the scan and return findings.

        This is the main entry point. The context contains the project
        manifest, configuration, and list of files to scan.

        Args:
            context: Scan context with project info and file list.

        Returns:
            List of Finding objects discovered by this scanner.
        """
        ...


class BaseScannerPlugin:
    """
    Convenience base class for scanner plugins.

    Provides default implementations so plugin authors only need to
    override `scan()` and set class attributes. Not required — plugins
    can implement the ScannerPlugin protocol directly.
    """

    _name: str = "base"
    _version: str = "0.1.0"
    _description: str = "Base scanner plugin"
    _categories: list[str] = []
    _supported_languages: list[str] = ["*"]

    def __init__(self) -> None:
        self._config: dict[str, Any] = {}

    @property
    def name(self) -> str:
        return self._name

    @property
    def version(self) -> str:
        return self._version

    @property
    def description(self) -> str:
        return self._description

    @property
    def categories(self) -> list[str]:
        return self._categories

    @property
    def supported_languages(self) -> list[str]:
        return self._supported_languages

    def configure(self, config: dict[str, Any]) -> None:
        """Store configuration for later use in scan()."""
        self._config = config

    def scan(self, context: ScanContext) -> list[Finding]:
        """Override this method to implement scanning logic."""
        raise NotImplementedError(f"{self.name} plugin must implement scan()")

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r} v{self.version}>"
