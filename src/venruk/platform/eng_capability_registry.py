"""ENG-0008 — VPAS Capability Registry runtime (ENG-* identifiers)."""
from __future__ import annotations

from venruk.platform.eng_capability_catalog import (
    EXTENDED_CATALOG,
    EngCapabilityRecord,
    PLATFORM_CORE_CATALOG,
    full_catalog,
)


class EngCapabilityRegistry:
    """
    Runtime registry mapping permanent ENG-* IDs to implementation modules.

    Distinct from ``venruk.copilot.capabilities.registry.CapabilityRegistry``
    (copilot dynamic capabilities) and ``venruk.platform.capability_inventory``
    (legacy name-only inventory).
    """

    def __init__(self) -> None:
        self._records: dict[str, EngCapabilityRecord] = full_catalog()

    def get(self, eng_id: str) -> EngCapabilityRecord:
        if eng_id not in self._records:
            raise KeyError(f"Unknown ENG capability: {eng_id}")
        return self._records[eng_id]

    def register(self, record: EngCapabilityRecord) -> None:
        self._records[record.eng_id] = record

    def list_ids(self) -> list[str]:
        return sorted(self._records.keys())

    def list_by_layer(self, layer: str) -> list[EngCapabilityRecord]:
        return [r for r in self._records.values() if r.layer == layer]

    def platform_core(self) -> list[EngCapabilityRecord]:
        return list(PLATFORM_CORE_CATALOG)

    def resolve_module(self, eng_id: str) -> str:
        return self.get(eng_id).module

    def register_intelligence_capabilities(self) -> list[str]:
        """Refresh ENG-0100…0114 metadata in the registry."""
        ids: list[str] = []
        for record in EXTENDED_CATALOG:
            if record.layer == "platform_intelligence":
                self.register(record)
                ids.append(record.eng_id)
        return ids

    def register_reasoning_capabilities(self) -> list[str]:
        """Refresh ENG-0200…0213 metadata in the registry."""
        ids: list[str] = []
        for record in EXTENDED_CATALOG:
            if record.layer == "engineering_reasoning":
                self.register(record)
                ids.append(record.eng_id)
        return ids

    def register_experience_capabilities(self) -> list[str]:
        """Refresh ENG-0300…0310 metadata in the registry."""
        ids: list[str] = []
        for record in EXTENDED_CATALOG:
            if record.layer == "engineering_experience":
                self.register(record)
                ids.append(record.eng_id)
        return ids

    def as_dict(self) -> dict[str, object]:
        return {
            "registry_version": "eng-capability-registry/1.0",
            "count": len(self._records),
            "capabilities": [r.to_dict() for r in self._records.values()],
        }


_global_registry: EngCapabilityRegistry | None = None


def get_eng_capability_registry() -> EngCapabilityRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = EngCapabilityRegistry()
    return _global_registry


def reset_eng_capability_registry() -> None:
    global _global_registry
    _global_registry = None
