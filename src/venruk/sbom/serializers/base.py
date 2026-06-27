"""SBOM serializer interfaces — SPDX and CycloneDX."""
from __future__ import annotations

from typing import Protocol

from venruk.sbom.models import SBOMDocument, SBOMFormat


class SBOMSerializer(Protocol):
    format: SBOMFormat

    def serialize(self, document: SBOMDocument) -> str: ...


class CycloneDXSerializer:
    format = SBOMFormat.CYCLONEDX

    def serialize(self, document: SBOMDocument) -> str:
        import json

        meta = document.metadata
        payload = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.4",
            "serialNumber": meta.serial_number,
            "version": 1,
            "metadata": {
                "timestamp": meta.timestamp.isoformat(),
                "tools": [
                    {
                        "vendor": "Venruk",
                        "name": meta.tool_name,
                        "version": meta.tool_version,
                    }
                ],
                "component": {
                    "type": "application",
                    "name": meta.project_name,
                },
                "properties": [
                    {"name": "venruk:document_id", "value": document.document_id()},
                    {"name": "venruk:scope", "value": meta.scope.value},
                ],
            },
            "components": [
                {
                    "type": c.component_type,
                    "name": c.name,
                    "version": c.version or "unknown",
                    "purl": c.purl,
                    "properties": [
                        {"name": k, "value": v} for k, v in c.properties.items()
                    ],
                }
                for c in document.components
            ],
        }
        return json.dumps(payload, indent=2)


class SPDXSerializer:
    format = SBOMFormat.SPDX

    def serialize(self, document: SBOMDocument) -> str:
        lines = [
            "SPDXVersion: SPDX-2.3",
            "DataLicense: CC0-1.0",
            f"SPDXID: SPDXRef-DOCUMENT",
            f"DocumentName: {document.metadata.project_name}",
            f"Created: {document.metadata.timestamp.isoformat()}",
            "",
        ]
        for idx, comp in enumerate(document.components, start=1):
            spdx_id = f"SPDXRef-Package-{idx}"
            lines.extend(
                [
                    f"PackageName: {comp.name}",
                    f"SPDXID: {spdx_id}",
                    f"VersionInfo: {comp.version or 'NOASSERTION'}",
                    f"ExternalRef: PACKAGE-MANAGER {comp.purl}" if comp.purl else "",
                    "",
                ]
            )
        return "\n".join(line for line in lines if line is not None)


def get_serializer(fmt: SBOMFormat) -> SBOMSerializer:
    if fmt == SBOMFormat.SPDX:
        return SPDXSerializer()
    return CycloneDXSerializer()
