"""Rank evidence by relevance."""
from __future__ import annotations

from venruk.copilot.evidence.citation import Citation


class EvidenceRanking:
    def rank(self, citations: tuple[Citation, ...], intent: str) -> tuple[Citation, ...]:
        if intent == "risk":
            return tuple(sorted(citations, key=lambda c: c.source != "gen1"))
        return citations
