"""Ecosystem marketplace registry (Phase 6 Layer 6 / P6-7)."""
from __future__ import annotations

from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.registry import MarketplaceRegistry, default_connector_catalog

__all__ = [
    "ConnectorManifest",
    "MarketplaceRegistry",
    "default_connector_catalog",
]

# Backward-compatible tuple for legacy imports
MARKETPLACE_CONNECTOR_IDS: tuple[str, ...] = tuple(
    manifest.plugin_id for manifest in default_connector_catalog()
)
