"""PromptAssembler — deterministic prompt construction (GA-10 v2.0)."""
from __future__ import annotations

from venruk.copilot.context.models import CopilotContext
from venruk.copilot.planner.models import PlannerResult
from venruk.copilot.prompt.compression import compress_evidence
from venruk.copilot.prompt.models import PromptContext, PromptDiagnostics, PromptEvidence, PromptMetrics
from venruk.copilot.prompt.renderer import render_prompt
from venruk.copilot.prompt.templates import get_template


class PromptAssembler:
    def __init__(self) -> None:
        self.metrics = PromptMetrics()

    def assemble(self, context: CopilotContext, plan: PlannerResult) -> str:
        tmpl = get_template(plan.intent)
        summary = compress_evidence(context.platform_summary, tmpl.max_evidence_items)
        pctx = PromptContext(
            query=context.query,
            intent=plan.intent,
            evidence=PromptEvidence(
                refs=tuple(context.evidence_refs),
                summary=summary,
            ),
            skill_hints=context.skill_hints,
        )
        prompt = render_prompt(pctx)
        self.metrics.assembly_count += 1
        self._last_diagnostics = PromptDiagnostics(
            template_id=tmpl.template_id,
            token_estimate=len(prompt) // 4,
        )
        return prompt

    @property
    def diagnostics(self) -> PromptDiagnostics:
        return getattr(self, "_last_diagnostics", PromptDiagnostics())
