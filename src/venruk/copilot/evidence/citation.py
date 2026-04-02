"""Citation model — links copilot answers to PlatformResult evidence (GA-10C)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Citation:
    scan_id: str
    source: str  # gen1 | gen2 | gen3
    ref_id: str
    label: str = ""
