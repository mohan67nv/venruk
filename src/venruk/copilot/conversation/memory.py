"""Short-term session memory."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SessionMemory:
    """Ephemeral working memory for active conversation turns."""

    slots: dict[str, Any] = field(default_factory=dict)
    token_estimate: int = 0

    def set(self, key: str, value: Any) -> None:
        self.slots[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self.slots.get(key, default)

    def clear(self) -> None:
        self.slots.clear()
        self.token_estimate = 0
