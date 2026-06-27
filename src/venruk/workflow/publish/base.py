"""Shared workflow publish types."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PublishResult:
    target: str
    posted: bool
    error: str | None = None
    payload_preview: str | None = None
