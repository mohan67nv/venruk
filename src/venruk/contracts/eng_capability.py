"""ENG-0008 — ENG capability record contract."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

ENG_CAPABILITY_SCHEMA_VERSION = "eng_capability/1.0"


@dataclass(frozen=True)
class EngCapabilityDescriptor:
    eng_id: str
    name: str
    layer: str
    module: str
    status: str
    vpas_doc: str
    dependencies: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": ENG_CAPABILITY_SCHEMA_VERSION,
            "eng_id": self.eng_id,
            "name": self.name,
            "layer": self.layer,
            "module": self.module,
            "status": self.status,
            "vpas_doc": self.vpas_doc,
            "dependencies": list(self.dependencies),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EngCapabilityDescriptor:
        return cls(
            eng_id=str(data["eng_id"]),
            name=str(data["name"]),
            layer=str(data["layer"]),
            module=str(data["module"]),
            status=str(data["status"]),
            vpas_doc=str(data["vpas_doc"]),
            dependencies=tuple(str(d) for d in data.get("dependencies", ())),
        )
