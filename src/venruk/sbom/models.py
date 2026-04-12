"""SBOM domain models — Phase 5 foundation."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)

SBOM_MODEL_VERSION = "1.0"


class SBOMFormat(str, Enum):
    SPDX = "spdx"
    CYCLONEDX = "cyclonedx"


@dataclass(frozen=True)
class SBOMComponent:
    name: str
    version: str
    purl: str = ""
    component_type: str = "library"
    ecosystem: str = ""
    is_dev: bool = False
    licenses: tuple[str, ...] = ()
    properties: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "purl": self.purl,
            "type": self.component_type,
            "ecosystem": self.ecosystem,
            "is_dev": self.is_dev,
            "licenses": list(self.licenses),
            "properties": dict(self.properties),
        }


@dataclass(frozen=True)
class SBOMMetadata:
    project_name: str
    serial_number: str
    timestamp: datetime
    tool_name: str = "venruk"
    tool_version: str = "0.1.0"
    platform_version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version=SBOM_MODEL_VERSION,
            engine_version=SBOM_MODEL_VERSION,
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="sbom",
            engine_version=SBOM_MODEL_VERSION,
        )
    )
    confidence: PlatformConfidence = field(
        default_factory=lambda: PlatformConfidence(
            score=0.9,
            source="dependency-manifest-parse",
            explanation="Parsed from project manifests",
        )
    )
    lifecycle: PlatformLifecycle = field(
        default_factory=lambda: PlatformLifecycle(produced_at=datetime.now(UTC))
    )
    scope: PlatformScope = PlatformScope.REPOSITORY

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_name": self.project_name,
            "serial_number": self.serial_number,
            "timestamp": self.timestamp.isoformat(),
            "tool_name": self.tool_name,
            "tool_version": self.tool_version,
            "platform_version": self.platform_version.to_dict(),
            "provenance": {
                "engine_name": self.provenance.engine_name,
                "engine_version": self.provenance.engine_version,
            },
            "confidence": {
                "score": self.confidence.score,
                "source": self.confidence.source,
            },
            "scope": self.scope.value,
        }


@dataclass(frozen=True)
class SBOMDocument:
    metadata: SBOMMetadata
    components: tuple[SBOMComponent, ...]
    format: SBOMFormat = SBOMFormat.CYCLONEDX

    @property
    def component_count(self) -> int:
        return len(self.components)

    def document_id(self) -> str:
        return generate_id(
            "sbom",
            self.metadata.project_name,
            self.metadata.serial_number,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id(),
            "format": self.format.value,
            "metadata": self.metadata.to_dict(),
            "components": [c.to_dict() for c in self.components],
            "component_count": self.component_count,
        }
