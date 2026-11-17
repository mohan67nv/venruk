"""PC-04 Engineering Copilot — product facade.

Elevates the existing ``copilot.kernel.CopilotKernel`` (no rebuild) into a
product-layer capability with strict spec safety rules (`04_ENGINEERING_COPILOT.md`):

  * Never invent repository information — answers require evidence.
  * Always reference engineering evidence (citations attached).
  * Respect confidence scores; distinguish facts from recommendations.
  * Ground guidance in ReasoningCoordinator (ENG-0201) + IntelligenceCoordinator.

The facade is the single product entry for chat / explain / analyze across all
surfaces (dashboard, CLI, MCP). Feature flag: ``product.copilot``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

COPILOT_ANSWER_VERSION = "product-copilot-answer/1.0"

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class CopilotAnswer:
    """A grounded copilot answer — facts and recommendations kept distinct."""

    query: str
    answer: str
    has_evidence: bool
    citations: tuple[str, ...]
    confidence: float
    facts: tuple[str, ...] = ()
    recommendations: tuple[str, ...] = ()
    reasoning_trace_id: str = ""
    grounded: bool = True
    version: str = COPILOT_ANSWER_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "answer": self.answer,
            "has_evidence": self.has_evidence,
            "citations": list(self.citations),
            "confidence": self.confidence,
            "facts": list(self.facts),
            "recommendations": list(self.recommendations),
            "reasoning_trace_id": self.reasoning_trace_id,
            "grounded": self.grounded,
            "version": self.version,
        }


class CopilotService:
    """PC-04 product facade over CopilotKernel + reasoning grounding."""

    PRODUCT_ID = "PC-04"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
        kernel: Any | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()
        self._kernel = kernel  # lazy — CopilotKernel constructed on first use

    def _get_kernel(self, *, billing_tier: str = "free") -> Any:
        if self._kernel is None:
            from venruk.copilot.config import CopilotConfig
            from venruk.copilot.kernel import CopilotKernel

            self._kernel = CopilotKernel(CopilotConfig(billing_tier=billing_tier))
        elif billing_tier and hasattr(self._kernel, "config"):
            from dataclasses import replace

            self._kernel.config = replace(self._kernel.config, billing_tier=billing_tier)
        return self._kernel

    def chat(
        self,
        query: str,
        *,
        session_id: str | None = None,
        tenant_id: str = "default",
        billing_tier: str = "free",
    ) -> CopilotAnswer:
        """Conversational answer via kernel; enriched with grounding metadata."""
        from venruk.copilot.models import CopilotScope

        kernel = self._get_kernel(billing_tier=billing_tier)
        response = kernel.ask(
            query,
            session_id=session_id,
            scope=CopilotScope(
                organization_id="default",
                tenant_id=tenant_id,
                project_root=str(self._root),
            ),
        )
        confidence = self._confidence_value(response)
        citations = getattr(response, "citation_labels", ())
        return CopilotAnswer(
            query=query,
            answer=response.answer,
            has_evidence=bool(response.has_evidence),
            citations=tuple(citations),
            confidence=confidence,
            grounded=bool(response.has_evidence),
        )

    def explain(
        self,
        workspace: EngineeringWorkspace,
        *,
        topic: str = "health",
    ) -> CopilotAnswer:
        """Explain a repository aspect grounded in intelligence + reasoning evidence.

        Facts come from verified intelligence; recommendations come from reasoning.
        The two are never conflated (spec Safety Rules).
        """
        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        reasoning = self._core.reason(workspace, intelligence)
        repo = workspace.repository_summary

        facts = (
            f"Grade: {getattr(repo, 'grade', 'n/a')} (score {getattr(repo, 'overall_score', 0.0)})",
            f"Findings: {getattr(repo, 'finding_count', 0)} "
            f"(critical {getattr(repo, 'critical_count', 0)}, high {getattr(repo, 'high_count', 0)})",
            f"Review status: {workspace.health.status}",
        )
        recommendations = tuple(
            str(rec.get("title") or rec.get("recommendation_id") or "recommendation")
            for rec in reasoning.recommendations[:5]
        )
        citations = (f"repo={workspace.repo_id}", f"scan={workspace.scan_id}")
        answer = self._compose_explanation(topic, facts, recommendations)
        return CopilotAnswer(
            query=f"explain:{topic}",
            answer=answer,
            has_evidence=True,
            citations=citations,
            confidence=1.0,
            facts=facts,
            recommendations=recommendations,
            reasoning_trace_id=reasoning.trace_id,
            grounded=True,
        )

    @staticmethod
    def _compose_explanation(
        topic: str,
        facts: tuple[str, ...],
        recommendations: tuple[str, ...],
    ) -> str:
        lines = [f"Here is what the evidence shows about {topic}:"]
        lines.extend(f"  • {fact}" for fact in facts)
        if recommendations:
            lines.append("Recommended next steps (reasoning-derived):")
            lines.extend(f"  → {rec}" for rec in recommendations)
        return "\n".join(lines)

    @staticmethod
    def _confidence_value(response: Any) -> float:
        conf = getattr(response, "confidence", None)
        if conf is None:
            return 0.0
        for attr in ("score", "value", "overall"):
            val = getattr(conf, attr, None)
            if isinstance(val, (int, float)):
                return float(val)
        return 1.0 if getattr(response, "has_evidence", False) else 0.0

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: CopilotService | None = None


def get_copilot_service(*, project_root: Path | str | None = None) -> CopilotService:
    global _service
    if _service is None or project_root is not None:
        _service = CopilotService(project_root=project_root)
    return _service


def reset_copilot_service() -> None:
    global _service
    _service = None
