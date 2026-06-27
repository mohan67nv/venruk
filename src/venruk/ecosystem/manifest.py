"""P6-7 — connector plugin manifest schema v1."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ConnectorManifest:
    """Signed marketplace connector manifest (P6-E5)."""

    plugin_id: str
    name: str
    vendor: str
    version: str
    category: str
    capabilities: tuple[str, ...] = ()
    schema_version: str = "connector_manifest.v1"
    signature: str = ""
    certified: bool = False
    certified_at: str = ""

    def to_dict(self, *, include_signature: bool = True) -> dict[str, Any]:
        payload = {
            "schema_version": self.schema_version,
            "plugin_id": self.plugin_id,
            "name": self.name,
            "vendor": self.vendor,
            "version": self.version,
            "category": self.category,
            "capabilities": list(self.capabilities),
            "certified": self.certified,
            "certified_at": self.certified_at,
        }
        if include_signature:
            payload["signature"] = self.signature
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ConnectorManifest:
        return cls(
            plugin_id=str(data["plugin_id"]),
            name=str(data["name"]),
            vendor=str(data.get("vendor", "venruk")),
            version=str(data["version"]),
            category=str(data.get("category", "integration")),
            capabilities=tuple(str(c) for c in data.get("capabilities", ())),
            schema_version=str(data.get("schema_version", "connector_manifest.v1")),
            signature=str(data.get("signature", "")),
            certified=bool(data.get("certified", False)),
            certified_at=str(data.get("certified_at", "")),
        )


def validate_manifest(manifest: ConnectorManifest) -> bool:
    if not manifest.plugin_id or not manifest.version or not manifest.name:
        return False
    if manifest.schema_version != "connector_manifest.v1":
        return False
    if manifest.certified and not manifest.signature:
        return False
    return True
