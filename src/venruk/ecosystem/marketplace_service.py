"""P6-8 — marketplace dashboard/API service."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_installs import MarketplaceInstallStore
from venruk.ecosystem.registry import MarketplaceRegistry, default_connector_catalog


class MarketplaceService:
    """List, install, and enable certified marketplace connectors."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._registry = MarketplaceRegistry(self._root)
        self._installs = MarketplaceInstallStore(self._root)

    def _ensure_catalog(self) -> None:
        if self._registry.list_connectors():
            return
        for manifest in default_connector_catalog():
            self._registry.register(manifest)

    def list_connectors(self) -> list[dict[str, Any]]:
        self._ensure_catalog()
        enabled = self._installs.list_enabled()
        items: list[dict[str, Any]] = []
        for manifest in self._registry.list_connectors():
            payload = manifest.to_dict()
            payload["enabled"] = manifest.plugin_id in enabled
            payload["installed"] = manifest.certified or manifest.plugin_id in enabled
            items.append(payload)
        return items

    def enable_connector(self, plugin_id: str) -> dict[str, Any]:
        self._ensure_catalog()
        manifest = self._registry.get(plugin_id)
        if manifest is None:
            raise KeyError(f"Connector not found: {plugin_id}")
        if not manifest.certified:
            raise PermissionError(f"Connector {plugin_id} is not certified")
        self._installs.enable(plugin_id)
        return self._connector_view(manifest, enabled=True)

    def disable_connector(self, plugin_id: str) -> dict[str, Any]:
        self._ensure_catalog()
        manifest = self._registry.get(plugin_id)
        if manifest is None:
            raise KeyError(f"Connector not found: {plugin_id}")
        self._installs.disable(plugin_id)
        return self._connector_view(manifest, enabled=False)

    def install_connector(self, manifest: ConnectorManifest) -> dict[str, Any]:
        if not manifest.certified or not manifest.signature:
            raise PermissionError("Only signed certified connectors may be installed")
        self._registry.register(manifest)
        self._installs.enable(manifest.plugin_id)
        return self._connector_view(manifest, enabled=True)

    @staticmethod
    def _connector_view(manifest: ConnectorManifest, *, enabled: bool) -> dict[str, Any]:
        payload = manifest.to_dict()
        payload["enabled"] = enabled
        payload["installed"] = True
        return payload
