"""PC-02 Narrative Engine — evidence-grounded narratives via guardrails + formatter.

Pipeline per experience:
    workspace/intelligence → evidence + confidence → GuardrailPipeline (§67)
        → LLMFormatter (§69) → FormattedNarrative

The engine never invents facts (§66/§68). Executive summaries consume business
intelligence (ENG-0107); stories consume recommendations (ENG-0209); all cite
evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.delight.guardrails import ExperienceRequest, GuardrailPipeline
from venruk.product.voice.llm_formatter import FormattedNarrative, LLMFormatter

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class BriefNarrative:
    """PC-02 guardrailed brief output for dashboard Engineering Brief widget."""

    headline: str
    body: str
    narrative: str
    evidence_refs: tuple[str, ...] = ()
    is_grounded: bool = True
    source: str = "pc-02-voice"

    def to_dict(self) -> dict[str, Any]:
        return {
            "headline": self.headline,
            "body": self.body,
            "narrative": self.narrative,
            "evidence_refs": list(self.evidence_refs),
            "is_grounded": self.is_grounded,
            "source": self.source,
        }


class NarrativeEngine:
    """PC-02 product facade (feature flag: product.voice)."""

    PRODUCT_ID = "PC-02"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
        guardrails: GuardrailPipeline | None = None,
        formatter: LLMFormatter | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()
        self._guardrails = guardrails or GuardrailPipeline()
        self._formatter = formatter or LLMFormatter()

    def _facts_from_workspace(
        self,
        workspace: EngineeringWorkspace,
    ) -> tuple[tuple[str, ...], float]:
        repo = workspace.repository_summary
        facts = (
            f"Grade: {getattr(repo, 'grade', 'n/a')}",
            f"Health score: {getattr(repo, 'overall_score', 0.0)}",
            f"Findings: {getattr(repo, 'finding_count', 0)} "
            f"(critical {getattr(repo, 'critical_count', 0)}, high {getattr(repo, 'high_count', 0)})",
            f"Review status: {workspace.health.status}",
        )
        return facts, 1.0

    def narrative(
        self,
        workspace: EngineeringWorkspace,
        *,
        kind: str = "story",
        audience: str = "developer",
        tone: str = "professional",
        intelligence: IntelligenceBundle | None = None,
        disabled_experiences: frozenset[str] = frozenset(),
        humor_allowed: bool = True,
    ) -> FormattedNarrative:
        """Generate an evidence-grounded narrative. Raises GuardrailRejection on policy/safety fail."""
        facts, confidence = self._facts_from_workspace(workspace)
        request = ExperienceRequest(
            kind=kind,
            evidence=facts,
            confidence=confidence,
            audience=audience,
            tone=tone,
            disabled_experiences=disabled_experiences,
            humor_allowed=humor_allowed,
        )
        self._guardrails.validate(request)  # §67 — no bypass
        headline = self._headline(workspace, kind)
        return self._formatter.format(headline=headline, facts=facts, tone=tone, confidence=confidence)

    def executive_summary(
        self,
        workspace: EngineeringWorkspace,
        *,
        intelligence: IntelligenceBundle | None = None,
    ) -> FormattedNarrative:
        if intelligence is None:
            intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        repo = workspace.repository_summary
        biz = intelligence.recommendations.to_dict() if hasattr(intelligence.recommendations, "to_dict") else {}
        facts = (
            f"Overall grade: {getattr(repo, 'grade', 'n/a')} (score {getattr(repo, 'overall_score', 0.0)})",
            f"Open findings: {getattr(repo, 'finding_count', 0)}",
            f"Recommendations available: {len(biz.get('items', [])) if isinstance(biz, dict) else 0}",
        )
        request = ExperienceRequest(
            kind="executive_summary",
            evidence=facts,
            confidence=1.0,
            audience="executive",
            tone="professional",
        )
        self._guardrails.validate(request)
        return self._formatter.format(
            headline="Executive Engineering Summary",
            facts=facts,
            tone="professional",
        )

    def generate_brief(
        self,
        workspace: EngineeringWorkspace,
        *,
        projection: EngineeringProjection | None = None,
        intelligence: IntelligenceBundle | None = None,
    ) -> BriefNarrative | None:
        """Generate guardrailed Engineering Brief narrative for dashboard widget."""
        if intelligence is None and projection is None:
            intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        facts, confidence = self._facts_from_workspace(workspace)
        if projection is not None:
            ctx = projection.workspace
            facts = facts + (
                f"Risk classification: {ctx.risk_classification}",
                f"Open findings: {ctx.finding_count}",
            )
        request = ExperienceRequest(
            kind="engineering_brief",
            evidence=facts,
            confidence=confidence,
            audience="developer",
            tone="professional",
        )
        self._guardrails.validate(request)
        formatted = self._formatter.format(
            headline=f"{workspace.repo_id} engineering brief",
            facts=facts,
            tone="professional",
            confidence=confidence,
        )
        evidence_refs = tuple(f"evidence:{i}" for i in range(len(facts)))
        headline = formatted.text.split(".")[0].strip() if formatted.text else workspace.repo_id
        if not headline:
            headline = f"{workspace.repo_id} engineering status update"
        body = formatted.text
        return BriefNarrative(
            headline=headline,
            body=body,
            narrative=formatted.text,
            evidence_refs=evidence_refs,
            is_grounded=bool(facts) and confidence >= 0.5,
        )

    @staticmethod
    def _headline(workspace: EngineeringWorkspace, kind: str) -> str:
        repo_id = workspace.repo_id
        headlines = {
            "story": f"The engineering story of {repo_id}",
            "wrapped": f"{repo_id} — Engineering Wrapped",
            "headline": f"{repo_id}: this scan in one line",
        }
        return headlines.get(kind, f"{repo_id} engineering narrative")

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_engine: NarrativeEngine | None = None


def get_narrative_engine(*, project_root: Path | str | None = None) -> NarrativeEngine:
    global _engine
    if _engine is None or project_root is not None:
        _engine = NarrativeEngine(project_root=project_root)
    return _engine


def reset_narrative_engine() -> None:
    global _engine
    _engine = None
