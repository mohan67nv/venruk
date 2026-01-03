"""
Plugin registry — central store for all discovered scanner plugins.

Plugins register themselves here (either via entry points or manually).
The Orchestrator queries the registry to find which plugins to run.
"""

from __future__ import annotations

from typing import Any

from codecto.core.exceptions import PluginError
from codecto.plugins.base import ScannerPlugin
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class PluginRegistry:
    """
    Singleton registry for scanner plugins.

    Plugins are stored by name and can be queried by name, category,
    or supported language.
    """

    def __init__(self) -> None:
        self._plugins: dict[str, ScannerPlugin] = {}

    def register(self, plugin: ScannerPlugin) -> None:
        """
        Register a scanner plugin.

        Args:
            plugin: A plugin instance implementing ScannerPlugin protocol.

        Raises:
            PluginError: If a plugin with the same name is already registered.
        """
        if not isinstance(plugin, ScannerPlugin):
            raise PluginError(
                f"Object {plugin!r} does not implement ScannerPlugin protocol.",
                hint="Ensure your plugin has: name, version, description, categories, "
                     "supported_languages, configure(), and scan() methods.",
            )

        if plugin.name in self._plugins:
            existing = self._plugins[plugin.name]
            logger.warning(
                "plugin_override",
                plugin=plugin.name,
                old_version=existing.version,
                new_version=plugin.version,
            )

        self._plugins[plugin.name] = plugin
        logger.debug("plugin_registered", plugin=plugin.name, version=plugin.version)

    def get(self, name: str) -> ScannerPlugin:
        """
        Get a plugin by name.

        Args:
            name: Plugin name (e.g., 'secrets', 'sast').

        Returns:
            The plugin instance.

        Raises:
            PluginError: If plugin is not found.
        """
        if name not in self._plugins:
            available = ", ".join(sorted(self._plugins.keys()))
            raise PluginError(
                f"Plugin '{name}' not found. Available: {available or 'none'}",
                hint=f"Available plugins: {available or 'none loaded'}",
            )
        return self._plugins[name]

    def get_many(self, names: list[str]) -> list[ScannerPlugin]:
        """
        Get multiple plugins by name.

        Args:
            names: List of plugin names.

        Returns:
            List of plugin instances (in order).

        Raises:
            PluginError: If any plugin is not found.
        """
        return [self.get(name) for name in names]

    def get_by_language(self, language: str) -> list[ScannerPlugin]:
        """
        Get all plugins that support a given language.

        Args:
            language: Language name (e.g., 'python', 'javascript').

        Returns:
            List of matching plugin instances.
        """
        return [
            plugin
            for plugin in self._plugins.values()
            if "*" in plugin.supported_languages or language in plugin.supported_languages
        ]

    def get_by_category(self, category: str) -> list[ScannerPlugin]:
        """
        Get all plugins that produce findings in a given category.

        Args:
            category: Finding category (e.g., 'security', 'quality').

        Returns:
            List of matching plugin instances.
        """
        return [
            plugin
            for plugin in self._plugins.values()
            if category in plugin.categories
        ]

    @property
    def all_plugins(self) -> dict[str, ScannerPlugin]:
        """Return all registered plugins as a dict."""
        return dict(self._plugins)

    @property
    def plugin_names(self) -> list[str]:
        """Return sorted list of all registered plugin names."""
        return sorted(self._plugins.keys())

    @property
    def count(self) -> int:
        """Return the number of registered plugins."""
        return len(self._plugins)

    def clear(self) -> None:
        """Remove all registered plugins (mainly for testing)."""
        self._plugins.clear()

    def __contains__(self, name: str) -> bool:
        return name in self._plugins

    def __len__(self) -> int:
        return len(self._plugins)

    def __repr__(self) -> str:
        return f"<PluginRegistry plugins={self.plugin_names}>"


# Global singleton registry
_global_registry: PluginRegistry | None = None


def get_registry() -> PluginRegistry:
    """Get the global plugin registry (creates one if needed)."""
    global _global_registry
    if _global_registry is None:
        _global_registry = PluginRegistry()
    return _global_registry


def reset_registry() -> None:
    """Reset the global registry (for testing)."""
    global _global_registry
    _global_registry = None
