"""Evidence summary for responses."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.copilot.evidence.citation import Citation


@dataclass(frozen=True)
class EvidenceSummary:
    citation_count: int
    has_platform_result: bool
    sources: tuple[str, ...]

    @classmethod
    def from_citations(cls, citations: tuple[Citation, ...]) -> "EvidenceSummary":
        sources = tuple(dict.fromkeys(c.source for c in citations))
        return cls(
            citation_count=len(citations),
            has_platform_result=any(c.source == "gen1" for c in citations),
            sources=sources,
        )
