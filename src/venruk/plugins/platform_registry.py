"""ENG-0009 — production plugin registry API with audit trail."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from venruk.plugins.base import ScannerPlugin
from venruk.plugins.loader import load_builtin_plugins, load_plugins
from venruk.plugins.registry import PluginRegistry, get_registry


@dataclass(frozen=True)
class PluginRegistration:
    name: str
    version: str
    module: str
    categories: tuple[str, ...]
    registered_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "version": self.version,
            "module": self.module,
            "categories": list(self.categories),
            "registered_at": self.registered_at,
        }


class PlatformPluginRegistry:
    """Formal plugin registry facade (ENG-0009)."""

    def __init__(self, inner: PluginRegistry | None = None) -> None:
        self._inner = inner or get_registry()
        self._audit: list[PluginRegistration] = []

    def ensure_loaded(self, *, builtins_only: bool = False) -> None:
        if self._inner.count:
            return
        if builtins_only:
            load_builtin_plugins(self._inner)
        else:
            load_plugins(self._inner)

    def register(self, plugin: ScannerPlugin) -> PluginRegistration:
        self._inner.register(plugin)
        reg = PluginRegistration(
            name=plugin.name,
            version=plugin.version,
            module=type(plugin).__module__,
            categories=tuple(plugin.categories),
            registered_at=datetime.now(UTC).isoformat(),
        )
        self._audit.append(reg)
        return reg

    def get(self, name: str) -> ScannerPlugin:
        self.ensure_loaded(builtins_only=True)
        return self._inner.get(name)

    def list_registrations(self) -> list[PluginRegistration]:
        self.ensure_loaded(builtins_only=True)
        return [
            PluginRegistration(
                name=p.name,
                version=p.version,
                module=type(p).__module__,
                categories=tuple(p.categories),
                registered_at=datetime.now(UTC).isoformat(),
            )
            for p in self._inner.all_plugins.values()
        ]

    def audit_trail(self) -> list[PluginRegistration]:
        return list(self._audit)

    @property
    def inner(self) -> PluginRegistry:
        return self._inner


_global_platform_plugin_registry: PlatformPluginRegistry | None = None


def get_platform_plugin_registry() -> PlatformPluginRegistry:
    global _global_platform_plugin_registry
    if _global_platform_plugin_registry is None:
        _global_platform_plugin_registry = PlatformPluginRegistry()
    return _global_platform_plugin_registry


def reset_platform_plugin_registry() -> None:
    global _global_platform_plugin_registry
    _global_platform_plugin_registry = None
