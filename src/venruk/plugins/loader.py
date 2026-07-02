"""
Dynamic plugin loader — discovers and loads plugins from entry points.

Plugins are registered via pyproject.toml entry points under the
'venruk.plugins' group. This allows community plugins to be installed
as separate packages and automatically discovered.
"""

from __future__ import annotations

import hashlib
import importlib
import os
from importlib.metadata import entry_points
from typing import Any

from venruk.core.exceptions import PluginError
from venruk.plugins.base import ScannerPlugin
from venruk.plugins.registry import PluginRegistry, get_registry
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

ENTRY_POINT_GROUP = "venruk.plugins"


def plugin_trust_mode() -> str:
    """``open`` (default) or ``enterprise`` (allowlist + optional hash pins)."""
    return os.environ.get("VENRUK_PLUGIN_TRUST_MODE", "open").lower()


def plugin_allowlist() -> set[str]:
    raw = os.environ.get("VENRUK_PLUGIN_ALLOWLIST", "")
    return {name.strip() for name in raw.split(",") if name.strip()}


def plugin_hash_pins() -> dict[str, str]:
    """Optional ``name=sha256hex`` pins from ``VENRUK_PLUGIN_HASH_PINS``."""
    raw = os.environ.get("VENRUK_PLUGIN_HASH_PINS", "")
    pins: dict[str, str] = {}
    for item in raw.split(","):
        if "=" in item:
            name, digest = item.split("=", 1)
            pins[name.strip()] = digest.strip().lower()
    return pins


def _entry_point_module_hash(ep: Any) -> str:
    module = importlib.import_module(ep.module)
    source = getattr(module, "__file__", "") or ep.value
    return hashlib.sha256(str(source).encode()).hexdigest()


def _enforce_plugin_trust(ep: Any) -> bool:
    """Return True if plugin may load; False to skip."""
    if plugin_trust_mode() != "enterprise":
        return True
    allowlist = plugin_allowlist()
    if allowlist and ep.name not in allowlist:
        logger.warning("plugin_blocked_allowlist", entry_point=ep.name)
        return False
    pins = plugin_hash_pins()
    expected = pins.get(ep.name)
    if expected:
        actual = _entry_point_module_hash(ep)
        if actual != expected:
            logger.warning(
                "plugin_blocked_hash_mismatch",
                entry_point=ep.name,
                expected=expected[:12],
                actual=actual[:12],
            )
            return False
    return True


def load_plugins(registry: PluginRegistry | None = None) -> PluginRegistry:
    """
    Discover and load all plugins from entry points.

    Scans the 'venruk.plugins' entry point group and instantiates
    each plugin class, registering it in the plugin registry.

    Args:
        registry: Plugin registry to use. Uses global registry if None.

    Returns:
        The populated PluginRegistry.
    """
    if registry is None:
        registry = get_registry()

    # Discover entry points
    discovered = entry_points(group=ENTRY_POINT_GROUP)
    logger.debug("plugin_discovery_start", entry_point_count=len(discovered))

    for ep in discovered:
        if not _enforce_plugin_trust(ep):
            continue
        try:
            plugin_class = ep.load()
            plugin_instance = plugin_class()

            if not isinstance(plugin_instance, ScannerPlugin):
                logger.warning(
                    "plugin_invalid_protocol",
                    name=ep.name,
                    hint="Plugin does not implement ScannerPlugin protocol",
                )
                continue

            registry.register(plugin_instance)
            logger.debug(
                "plugin_loaded",
                name=plugin_instance.name,
                version=plugin_instance.version,
            )

        except Exception as e:
            logger.warning(
                "plugin_load_failed",
                entry_point=ep.name,
                error=str(e),
            )
            # Don't crash — continue loading other plugins

    logger.info(
        "plugin_discovery_complete",
        loaded=registry.count,
        plugins=registry.plugin_names,
    )
    return registry


def load_plugin_from_module(
    module_path: str,
    class_name: str,
    registry: PluginRegistry | None = None,
) -> ScannerPlugin:
    """
    Load a single plugin from a Python module path.

    Useful for loading plugins programmatically (e.g., from config).

    Args:
        module_path: Dotted Python module path (e.g., 'my_plugin.scanner').
        class_name: Name of the class to instantiate.
        registry: Optional registry to register the plugin in.

    Returns:
        The instantiated plugin.

    Raises:
        PluginError: If module or class cannot be loaded.
    """
    try:
        module = importlib.import_module(module_path)
        plugin_class = getattr(module, class_name)
        plugin = plugin_class()

        if not isinstance(plugin, ScannerPlugin):
            raise PluginError(
                f"{class_name} from {module_path} does not implement ScannerPlugin protocol."
            )

        if registry is not None:
            registry.register(plugin)

        return plugin

    except ImportError as e:
        raise PluginError(
            f"Cannot import module '{module_path}': {e}",
            hint="Ensure the plugin package is installed.",
        ) from e
    except AttributeError as e:
        raise PluginError(
            f"Class '{class_name}' not found in '{module_path}': {e}",
            hint=f"Check that {module_path} exports a class named {class_name}.",
        ) from e


def load_builtin_plugins(registry: PluginRegistry | None = None) -> PluginRegistry:
    """
    Load built-in scanner plugins directly (without entry points).

    This is used as a fallback when running from source (development mode)
    where entry points may not be installed yet.

    Args:
        registry: Plugin registry to use. Uses global registry if None.

    Returns:
        The populated PluginRegistry.
    """
    if registry is None:
        registry = get_registry()

    builtin_scanners = [
        ("venruk.scanners.secrets", "SecretsScanner"),
        ("venruk.scanners.quality", "QualityScanner"),
        ("venruk.scanners.sast", "SASTScanner"),
        ("venruk.scanners.dependencies", "DependencyScanner"),
        ("venruk.scanners.architecture", "ArchitectureScanner"),
        ("venruk.scanners.config_audit", "ConfigAuditScanner"),
        ("venruk.scanners.docker.scanner", "DockerScanner"),
        ("venruk.scanners.kubernetes.scanner", "KubernetesScanner"),
        ("venruk.scanners.iac.scanner", "TerraformScanner"),
        ("venruk.scanners.external.plugin", "ExternalScannerPlugin"),
        ("venruk.sbom.scanner", "SBOMScanner"),
    ]

    for module_path, class_name in builtin_scanners:
        try:
            load_plugin_from_module(module_path, class_name, registry)
        except PluginError as e:
            logger.debug(
                "builtin_plugin_skip",
                module=module_path,
                reason=str(e),
            )

    return registry
