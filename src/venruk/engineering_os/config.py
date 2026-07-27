"""ENG-0715 — System Configuration Manager."""
from __future__ import annotations

from typing import Any


class SystemConfigManager:
    """ENG-0715 — manages platform configuration."""

    ENG_ID = "ENG-0715"

    def __init__(self) -> None:
        self._values: dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        return self._values.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._values[key] = value

    def reload(self) -> None:
        """MVP reload — no external source; hook for Sprint 12."""

    def snapshot(self) -> dict[str, Any]:
        return dict(self._values)
