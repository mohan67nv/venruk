"""Scanner metadata catalog — Phase 5 registry expansion."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from venruk.plugins.base import ScannerPlugin
from venruk.plugins.registry import PluginRegistry, get_registry
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

SBOM_API_VERSION = "sbom/1.0"


@dataclass(frozen=True)
class ScannerMetadata:
    name: str
    version: str
    description: str
    supported_languages: tuple[str, ...]
    ecosystems: tuple[str, ...] = ()
    frameworks: tuple[str, ...] = ()
    dependency_scanning: bool = False
    license_scanning: bool = False
    sbom_capable: bool = False
    security_capable: bool = False
    execution_requirements: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    rule_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "supported_languages": list(self.supported_languages),
            "ecosystems": list(self.ecosystems),
            "frameworks": list(self.frameworks),
            "dependency_scanning": self.dependency_scanning,
            "license_scanning": self.license_scanning,
            "sbom_capable": self.sbom_capable,
            "security_capable": self.security_capable,
            "execution_requirements": list(self.execution_requirements),
            "categories": list(self.categories),
            "rule_count": self.rule_count,
        }


# Static capability map for built-in scanners (extensible via register_metadata)
_DEFAULT_METADATA: dict[str, dict[str, Any]] = {
    "secrets": {
        "ecosystems": ("*",),
        "security_capable": True,
        "execution_requirements": ("filesystem",),
    },
    "quality": {
        "ecosystems": ("python", "javascript"),
        "execution_requirements": ("filesystem",),
    },
    "sast": {
        "ecosystems": ("python", "javascript", "typescript", "go", "java", "terraform"),
        "frameworks": ("django", "flask", "fastapi", "express"),
        "security_capable": True,
        "execution_requirements": ("filesystem", "ast"),
        "rule_count": 60,
    },
    "dependencies": {
        "ecosystems": ("pypi", "npm"),
        "dependency_scanning": True,
        "license_scanning": True,
        "sbom_capable": True,
        "security_capable": True,
        "execution_requirements": ("network-optional",),
    },
    "architecture": {
        "ecosystems": ("python",),
        "execution_requirements": ("filesystem",),
    },
    "config_audit": {
        "security_capable": True,
        "execution_requirements": ("filesystem",),
    },
    "docker": {
        "ecosystems": ("oci",),
        "security_capable": True,
        "frameworks": ("docker"),
    },
    "kubernetes": {
        "ecosystems": ("kubernetes",),
        "security_capable": True,
        "frameworks": ("kubernetes"),
    },
    "terraform": {
        "ecosystems": ("terraform",),
        "supported_languages": ("terraform", "hcl"),
        "security_capable": True,
        "frameworks": ("terraform"),
    },
    "external": {
        "execution_requirements": ("external-tool",),
    },
    "sbom": {
        "ecosystems": ("pypi", "npm"),
        "dependency_scanning": True,
        "license_scanning": True,
        "sbom_capable": True,
        "execution_requirements": ("filesystem",),
    },
}


@dataclass
class ScannerMetadataRegistry:
    """Extended registry wrapping PluginRegistry with rich metadata."""

    plugin_registry: PluginRegistry = field(default_factory=get_registry)
    _metadata: dict[str, ScannerMetadata] = field(default_factory=dict)
    _extras: dict[str, dict[str, Any]] = field(default_factory=dict)

    def register_metadata(self, name: str, **kwargs: Any) -> None:
        self._extras[name] = kwargs

    def build_from_plugins(self, *, force: bool = False) -> int:
        if self._metadata and not force:
            return len(self._metadata)
        start = time.perf_counter()
        self._metadata.clear()
        for name, plugin in self.plugin_registry.all_plugins.items():
            defaults = _DEFAULT_METADATA.get(name, {})
            extras = self._extras.get(name, {})
            merged = {**defaults, **extras}
            self._metadata[name] = ScannerMetadata(
                name=plugin.name,
                version=plugin.version,
                description=plugin.description,
                supported_languages=tuple(plugin.supported_languages),
                ecosystems=tuple(merged.get("ecosystems", ())),
                frameworks=tuple(merged.get("frameworks", ())),
                dependency_scanning=bool(merged.get("dependency_scanning", False)),
                license_scanning=bool(merged.get("license_scanning", False)),
                sbom_capable=bool(merged.get("sbom_capable", False)),
                security_capable=bool(merged.get("security_capable", False)),
                execution_requirements=tuple(merged.get("execution_requirements", ())),
                categories=tuple(plugin.categories),
                rule_count=int(merged.get("rule_count", 0)),
            )
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.debug(
            "scanner_metadata_built",
            count=len(self._metadata),
            elapsed_ms=round(elapsed_ms, 3),
        )
        return len(self._metadata)

    def get(self, name: str) -> ScannerMetadata:
        if name not in self._metadata:
            self.build_from_plugins()
        if name not in self._metadata:
            raise KeyError(f"No metadata for scanner {name!r}")
        return self._metadata[name]

    def all_metadata(self) -> dict[str, ScannerMetadata]:
        if not self._metadata:
            self.build_from_plugins()
        return dict(self._metadata)

    def lookup_by_language(self, language: str) -> list[ScannerMetadata]:
        if not self._metadata:
            self.build_from_plugins()
        return [
            m
            for m in self._metadata.values()
            if "*" in m.supported_languages or language in m.supported_languages
        ]

    def sbom_capable_scanners(self) -> list[ScannerMetadata]:
        if not self._metadata:
            self.build_from_plugins()
        return [m for m in self._metadata.values() if m.sbom_capable]


_global_metadata_registry: ScannerMetadataRegistry | None = None


def get_scanner_metadata_registry() -> ScannerMetadataRegistry:
    global _global_metadata_registry
    if _global_metadata_registry is None:
        _global_metadata_registry = ScannerMetadataRegistry()
    return _global_metadata_registry


def metadata_for_plugin(plugin: ScannerPlugin) -> ScannerMetadata:
    reg = get_scanner_metadata_registry()
    reg.build_from_plugins()
    return reg.get(plugin.name)
