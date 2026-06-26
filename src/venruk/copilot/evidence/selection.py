"""Select evidence subset within budget."""
from __future__ import annotations

from venruk.copilot.evidence.citation import Citation


class EvidenceSelection:
    def select(self, citations: tuple[Citation, ...], max_items: int = 10) -> tuple[Citation, ...]:
        return citations[:max_items]
