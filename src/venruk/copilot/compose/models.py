"""Response models."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.copilot.evidence.citation import Citation, EvidenceRef
from venruk.copilot.models import OutputFormat
from venruk.platform import PlatformConfidence, PlatformProvenance


@dataclass(frozen=True)
class ResponseMetadata:
    evidence_summary: int = 0
    template_id: str = "default"
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class CopilotResponse:
    response_id: str
    format: OutputFormat
    content: str | dict[str, Any]
    citations: tuple[Citation, ...]
    has_evidence: bool
    confidence: PlatformConfidence
    provenance: PlatformProvenance
    evidence_refs: tuple[EvidenceRef, ...] = ()
    metadata: ResponseMetadata = field(default_factory=ResponseMetadata)
    raw_model_output: str | None = None

    @property
    def answer(self) -> str:
        if isinstance(self.content, str):
            return self.content
        return str(self.content.get("text", self.content.get("summary", "")))

    @property
    def citation_labels(self) -> tuple[str, ...]:
        return tuple(c.label or f"{c.source}:{c.ref_id}" for c in self.citations)
