"""SBOM export abstraction."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from venruk.sbom.models import SBOMComponent, SBOMDocument, SBOMFormat, SBOMMetadata
from venruk.sbom.serializers.base import CycloneDXSerializer, SPDXSerializer, SBOMSerializer

# IF IS12 — retention and size limits (IF-L-6)
MAX_SBOM_OUTPUT_BYTES = 50 * 1024 * 1024
DEFAULT_SBOM_RETENTION_DAYS = 90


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
        content = serializer.serialize(document)
        return enforce_sbom_size_limit(content)

    def export_to_file(
        self,
        document: SBOMDocument,
        fmt: SBOMFormat,
        output: Path,
    ) -> Path:
        content = self.export(document, fmt)
        output.write_text(content, encoding="utf-8")
        return output


def enforce_sbom_size_limit(content: str, *, max_bytes: int = MAX_SBOM_OUTPUT_BYTES) -> str:
    """Reject SBOM exports exceeding retention size cap."""
    encoded = content.encode("utf-8")
    if len(encoded) > max_bytes:
        raise ValueError(
            f"SBOM export exceeds {max_bytes} bytes ({len(encoded)} bytes); "
            "split components or raise retention policy."
        )
    return content


def apply_sbom_retention(directory: Path, *, retention_days: int = DEFAULT_SBOM_RETENTION_DAYS) -> int:
    """Delete SBOM files older than retention window; returns deleted count."""
    if not directory.exists():
        return 0
    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    deleted = 0
    for path in directory.glob("**/*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".json", ".xml", ".spdx", ".cdx"}:
            continue
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        if mtime < cutoff:
            path.unlink(missing_ok=True)
            deleted += 1
    return deleted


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
