"""Format evidence for prompts and responses."""
from __future__ import annotations

from venruk.copilot.evidence.citation import Citation


class EvidenceFormatter:
    def format_citations(self, citations: tuple[Citation, ...]) -> tuple[str, ...]:
        return tuple(c.label or f"{c.source}:{c.ref_id}" for c in citations)
