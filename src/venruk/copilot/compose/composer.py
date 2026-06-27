"""ResponseComposer — platform owns final responses (GA-10 v2.0)."""
from __future__ import annotations

import uuid
from typing import Any

from venruk.copilot.compose.formats import StructuredOutputSpec
from venruk.copilot.compose.models import CopilotResponse, ResponseMetadata
from venruk.copilot.compose.renderers import render
from venruk.copilot.evidence.citation import Citation, EvidenceRef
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
        output_spec: StructuredOutputSpec | None = None,
    ) -> CopilotResponse:
        spec = output_spec or StructuredOutputSpec(format=output_format)
        citations_objs = EvidenceResolver().resolve(query, intent, platform_result)
        has_evidence = bool(citations_objs) or platform_result is not None
        summary = EvidenceSummary.from_citations(citations_objs)

        content = raw.text
        if not has_evidence:
            content = NO_EVIDENCE_MESSAGE

        evidence_refs = tuple(
            EvidenceRef(ref_id=c.ref_id, source=c.source, scan_id=c.scan_id, label=c.label)
            for c in citations_objs
        )
        if platform_result and not evidence_refs:
            scan_id = getattr(platform_result, "scan_id", "")
            if scan_id:
                evidence_refs = (EvidenceRef(ref_id=scan_id, source="gen1", scan_id=scan_id),)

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
            format=spec.format,
            content=content,
            citations=citations_objs,
            has_evidence=has_evidence,
            confidence=confidence,
            provenance=provenance,
            evidence_refs=evidence_refs,
            metadata=ResponseMetadata(
                evidence_summary=summary.citation_count,
                template_id=spec.template_id,
            ),
            raw_model_output=raw.text,
        )
        rendered = render(response, spec.format)
        if spec.format != OutputFormat.MARKDOWN and isinstance(rendered, dict):
            response = CopilotResponse(
                response_id=response.response_id,
                format=spec.format,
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
