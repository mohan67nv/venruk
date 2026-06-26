"""ResponseComposer — platform owns final responses (GA-10 v2.0)."""
from __future__ import annotations

import uuid
from typing import Any

from venruk.copilot.compose.models import CopilotResponse, StructuredOutputSpec
from venruk.copilot.compose.renderers import render
from venruk.copilot.evidence.formatter import EvidenceFormatter
from venruk.copilot.evidence.resolver import EvidenceResolver
from venruk.copilot.evidence.summary import EvidenceSummary
from venruk.copilot.models import COPILOT_ENGINE_NAME, COPILOT_ENGINE_VERSION, NO_EVIDENCE_MESSAGE, OutputFormat
from venruk.copilot.providers.base import ModelResponse
from venruk.platform import PlatformConfidence, PlatformProvenance


class ResponseComposer:
    def compose(
        self,
        query: str,
        intent: str,
        raw: ModelResponse,
        platform_result: Any | None,
        *,
        output_format: OutputFormat = OutputFormat.MARKDOWN,
    ) -> CopilotResponse:
        citations_objs = EvidenceResolver().resolve(query, intent, platform_result)
        citations = EvidenceFormatter().format_citations(citations_objs)
        has_evidence = bool(citations) or platform_result is not None
        summary = EvidenceSummary.from_citations(citations_objs)

        content = raw.text
        if not has_evidence:
            content = NO_EVIDENCE_MESSAGE

        confidence = PlatformConfidence(
            score=0.85 if has_evidence else 0.0,
            source=COPILOT_ENGINE_NAME,
            explanation="Evidence-backed" if has_evidence else "No platform evidence",
        )
        provenance = PlatformProvenance(
            engine_name=COPILOT_ENGINE_NAME,
            engine_version=COPILOT_ENGINE_VERSION,
            consumed_versions={"gen1": "frozen"},
        )

        response = CopilotResponse(
            response_id=str(uuid.uuid4()),
            format=output_format,
            content=content,
            citations=citations,
            has_evidence=has_evidence,
            confidence=confidence,
            provenance=provenance,
            evidence_refs=tuple(getattr(platform_result, "scan_id", "") for _ in [1] if platform_result),
            metadata={"evidence_summary": summary.citation_count},
            raw_model_output=raw.text,
        )
        rendered = render(response, output_format)
        if output_format != OutputFormat.MARKDOWN and isinstance(rendered, dict):
            response = CopilotResponse(
                response_id=response.response_id,
                format=output_format,
                content=rendered,
                citations=response.citations,
                has_evidence=response.has_evidence,
                confidence=response.confidence,
                provenance=response.provenance,
                evidence_refs=response.evidence_refs,
                metadata=response.metadata,
                raw_model_output=response.raw_model_output,
            )
        return response
