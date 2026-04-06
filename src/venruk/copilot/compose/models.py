"""Response models."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.copilot.models import OutputFormat
from venruk.platform import PlatformConfidence, PlatformProvenance


@dataclass(frozen=True)
class StructuredOutputSpec:
    format: OutputFormat
    schema_version: str = "1.0"


@dataclass
class CopilotResponse:
    response_id: str
    format: OutputFormat
    content: str | dict[str, Any]
    citations: tuple[str, ...]
    has_evidence: bool
    confidence: PlatformConfidence
    provenance: PlatformProvenance
    evidence_refs: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)
    raw_model_output: str | None = None

    @property
    def answer(self) -> str:
        if isinstance(self.content, str):
            return self.content
        return str(self.content.get("text", ""))
