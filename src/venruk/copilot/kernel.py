"""Copilot kernel — orchestrates context, prompt, and provider (GA-10A)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CopilotConfig:
    model_provider: str = "mock"
    max_tokens: int = 4096


@dataclass
class CopilotResponse:
    answer: str
    citations: tuple[str, ...]
    has_evidence: bool


class CopilotKernel:
    """
    Read-only copilot over Gen1–3 intelligence.

    Every answer must cite PlatformResult evidence or state no evidence.
    """

    def __init__(
        self,
        *,
        context_builder: Any,
        prompt_assembler: Any,
        provider: Any,
        config: CopilotConfig | None = None,
    ) -> None:
        self.config = config or CopilotConfig()
        self._context_builder = context_builder
        self._prompt_assembler = prompt_assembler
        self._provider = provider

    def ask(self, query: str, platform_result: Any | None = None) -> CopilotResponse:
        from venruk.copilot.evidence.resolver import EvidenceResolver

        ctx = self._context_builder.build(query, platform_result)
        self._enrich_with_capabilities(ctx, platform_result)
        prompt = self._prompt_assembler.assemble(ctx)
        raw = self._provider.complete(prompt, ctx)
        resolved = EvidenceResolver().resolve(query, ctx.intent, platform_result)
        citations = tuple(c.label or c.ref_id for c in resolved) or tuple(
            getattr(raw, "citations", ()) or ()
        )
        has_evidence = bool(citations) or platform_result is not None
        answer = getattr(raw, "text", str(raw))
        if not has_evidence:
            answer = "I don't have evidence for this in the accumulated intelligence."
        return CopilotResponse(answer=answer, citations=citations, has_evidence=has_evidence)

    def _enrich_with_capabilities(self, ctx: Any, platform_result: Any | None) -> None:
        from venruk.copilot.capabilities.history import HistoricalAnalysisCapability
        from venruk.copilot.capabilities.recommendation import RecommendationCapability
        from venruk.copilot.capabilities.risk import RiskExplanationCapability
        from venruk.copilot.capabilities.search import EngineeringSearchCapability

        handlers = {
            "risk": RiskExplanationCapability(),
            "search": EngineeringSearchCapability(),
            "dependency": EngineeringSearchCapability(),
            "history": HistoricalAnalysisCapability(),
            "general": RecommendationCapability(),
        }
        handler = handlers.get(ctx.intent, RecommendationCapability())
        extra = handler.enrich_context(platform_result)
        if extra:
            ctx.platform_summary = {**ctx.platform_summary, **extra}
