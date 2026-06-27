"""SBOM export abstraction."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from venruk.sbom.models import SBOMComponent, SBOMDocument, SBOMFormat, SBOMMetadata
from venruk.sbom.serializers.base import CycloneDXSerializer, SPDXSerializer, SBOMSerializer


class SBOMExporter:
    """Export SBOM documents via registered serializers."""

    _serializers: dict[SBOMFormat, SBOMSerializer] = {
        SBOMFormat.CYCLONEDX: CycloneDXSerializer(),
        SBOMFormat.SPDX: SPDXSerializer(),
    }

    def export(self, document: SBOMDocument, fmt: SBOMFormat) -> str:
        serializer = self._serializers.get(fmt)
        if serializer is None:
            raise ValueError(f"Unsupported SBOM format: {fmt}")
        return serializer.serialize(document)

    def export_to_file(
        self,
        document: SBOMDocument,
        fmt: SBOMFormat,
        output: Path,
    ) -> Path:
        content = self.export(document, fmt)
        output.write_text(content, encoding="utf-8")
        return output


def build_sbom_from_dependencies(
    project_path: Path,
    components: list[SBOMComponent],
) -> SBOMDocument:
    meta = SBOMMetadata(
        project_name=project_path.name,
        serial_number=f"urn:uuid:{uuid.uuid4()}",
        timestamp=datetime.now(UTC),
    )
    return SBOMDocument(metadata=meta, components=tuple(components))
