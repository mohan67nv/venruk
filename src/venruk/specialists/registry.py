"""Specialist registry — dynamic registration and discovery."""
from __future__ import annotations

from venruk.specialists.base import SpecialistProtocol
from venruk.specialists.models import SpecialistMetadata
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class SpecialistRegistry:
    def __init__(self) -> None:
        self._specialists: dict[str, SpecialistProtocol] = {}

    def register(self, specialist: SpecialistProtocol) -> None:
        meta = specialist.metadata
        if meta.identifier in self._specialists:
            logger.warning(
                "specialist_override",
                identifier=meta.identifier,
            )
        self._specialists[meta.identifier] = specialist
        logger.debug(
            "specialist_registered",
            identifier=meta.identifier,
            name=meta.name,
        )

    def get(self, identifier: str) -> SpecialistProtocol:
        if identifier not in self._specialists:
            raise KeyError(f"Specialist {identifier!r} not registered")
        return self._specialists[identifier]

    def all_specialists(self) -> tuple[SpecialistProtocol, ...]:
        return tuple(self._specialists.values())

    @property
    def identifiers(self) -> list[str]:
        return sorted(self._specialists.keys())

    @property
    def count(self) -> int:
        return len(self._specialists)

    def metadata_for_all(self) -> list[SpecialistMetadata]:
        return [s.metadata for s in self._specialists.values()]

    def clear(self) -> None:
        self._specialists.clear()


_global_registry: SpecialistRegistry | None = None


def get_specialist_registry() -> SpecialistRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = SpecialistRegistry()
    return _global_registry


def reset_specialist_registry() -> None:
    global _global_registry
    _global_registry = None
