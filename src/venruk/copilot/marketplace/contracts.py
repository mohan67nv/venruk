"""Marketplace extension contracts — architecture only."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PluginManifest:
    plugin_id: str
    plugin_type: str  # capability | skill | provider | tool
    version: str
    origin: str = "third_party"
    signature: str = ""


class CapabilityPlugin(Protocol):
    def capability_id(self) -> str: ...


class SkillPlugin(Protocol):
    def skill_id(self) -> str: ...


class ProviderPlugin(Protocol):
    def provider_id(self) -> str: ...


def validate_manifest(manifest: PluginManifest) -> bool:
    return bool(manifest.plugin_id and manifest.version)
