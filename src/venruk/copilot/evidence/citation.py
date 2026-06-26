"""Citation and EvidenceRef models (GA-10C)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Citation:
    scan_id: str
    source: str  # gen1 | gen2 | gen3
    ref_id: str
    label: str = ""


@dataclass(frozen=True)
class EvidenceRef:
    ref_id: str
    source: str
    scan_id: str = ""
    label: str = ""
