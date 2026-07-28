"""ENG-0010 — formal scanner registry API."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from venruk.plugins.loader import load_builtin_plugins
from venruk.plugins.registry import PluginRegistry, get_registry


@dataclass(frozen=True)
class ScannerRegistration:
    name: str
    version: str
    module: str
    categories: tuple[str, ...]
    supported_languages: tuple[str, ...]
    registered_at: str
    eng_id: str = "ENG-0010"
    certification: str = "builtin"

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "version": self.version,
            "module": self.module,
            "categories": list(self.categories),
            "supported_languages": list(self.supported_languages),
            "registered_at": self.registered_at,
            "eng_id": self.eng_id,
            "certification": self.certification,
        }


class ScannerRegistry:
    """Formal registry over scanner plugins (ENG-0010)."""

    def __init__(self, plugin_registry: PluginRegistry | None = None) -> None:
        self._plugins = plugin_registry or get_registry()
        self._audit: list[ScannerRegistration] = []

    def ensure_loaded(self) -> None:
        if not self._plugins.count:
            load_builtin_plugins(self._plugins)

    def register_plugin(self, plugin: object, *, module: str = "") -> ScannerRegistration:
        self._plugins.register(plugin)  # type: ignore[arg-type]
        return self._record(plugin, module=module)  # type: ignore[arg-type]

    def get(self, name: str) -> ScannerRegistration:
        self.ensure_loaded()
        plugin = self._plugins.get(name)
        return self._record(plugin, module=type(plugin).__module__)

    def sync_pipeline_registry(self, plugin_registry: PluginRegistry) -> list[ScannerRegistration]:
        """Bind ENG-0010 registrations to a pipeline plugin registry instance."""
        self._plugins = plugin_registry
        self._audit.clear()
        return self.list_all()

    def list_all(self) -> list[ScannerRegistration]:
        self.ensure_loaded()
        return [
            self._record(p, module=type(p).__module__)
            for p in self._plugins.all_plugins.values()
        ]

    def _record(self, plugin: object, *, module: str) -> ScannerRegistration:
        reg = ScannerRegistration(
            name=plugin.name,  # type: ignore[attr-defined]
            version=plugin.version,  # type: ignore[attr-defined]
            module=module or type(plugin).__module__,
            categories=tuple(plugin.categories),  # type: ignore[attr-defined]
            supported_languages=tuple(plugin.supported_languages),  # type: ignore[attr-defined]
            registered_at=datetime.now(UTC).isoformat(),
        )
        self._audit.append(reg)
        return reg


_global_scanner_registry: ScannerRegistry | None = None


def get_scanner_registry() -> ScannerRegistry:
    global _global_scanner_registry
    if _global_scanner_registry is None:
        _global_scanner_registry = ScannerRegistry()
    return _global_scanner_registry


def reset_scanner_registry() -> None:
    global _global_scanner_registry
    _global_scanner_registry = None
