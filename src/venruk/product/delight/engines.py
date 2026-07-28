"""DDE delight engines (§16–48) — roast, compliment, wrapped, achievement, share.

Every engine is a thin composer: it derives evidence from the workspace, builds an
``ExperienceRequest``, passes it through the ``GuardrailPipeline`` (§67), and
formats the PASS with the ``LLMFormatter`` (§69). Safety is guaranteed by the
pipeline — engines never re-implement policy/privacy/safety checks.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from venruk.product.delight.guardrails import ExperienceRequest, GuardrailPipeline
from venruk.product.voice.llm_formatter import FormattedNarrative, LLMFormatter

if TYPE_CHECKING:
    from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class DelightExperience:
    kind: str
    text: str
    evidence: tuple[str, ...]
    confidence: float
    schema: str = "dde-experience/1.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "text": self.text,
            "evidence": list(self.evidence),
            "confidence": self.confidence,
            "schema": self.schema,
        }


def _repo_facts(workspace: EngineeringWorkspace) -> tuple[tuple[str, ...], float]:
    repo = workspace.repository_summary
    facts = (
        f"grade={getattr(repo, 'grade', 'n/a')}",
        f"score={getattr(repo, 'overall_score', 0.0)}",
        f"findings={getattr(repo, 'finding_count', 0)}",
        f"critical={getattr(repo, 'critical_count', 0)}",
    )
    return facts, 1.0


class DelightEngines:
    """Composes delight experiences through the guardrail pipeline (§67)."""

    def __init__(
        self,
        *,
        guardrails: GuardrailPipeline | None = None,
        formatter: LLMFormatter | None = None,
    ) -> None:
        self._guardrails = guardrails or GuardrailPipeline()
        self._formatter = formatter or LLMFormatter()

    def _run(
        self,
        workspace: EngineeringWorkspace,
        *,
        kind: str,
        headline: str,
        tone: str,
        audience: str = "developer",
        disabled: frozenset[str] = frozenset(),
        humor_allowed: bool = True,
    ) -> DelightExperience:
        facts, confidence = _repo_facts(workspace)
        request = ExperienceRequest(
            kind=kind,
            evidence=facts,
            confidence=confidence,
            audience=audience,
            tone=tone,
            disabled_experiences=disabled,
            humor_allowed=humor_allowed,
            payload={"target": "repository"},  # §68 — never an individual
        )
        self._guardrails.validate(request)  # raises GuardrailRejection on fail
        narrative = self._formatter.format(headline=headline, facts=facts, tone=tone, confidence=confidence)
        return DelightExperience(kind=kind, text=narrative.text, evidence=facts, confidence=confidence)

    def roast(self, workspace: EngineeringWorkspace, **policy: Any) -> DelightExperience:
        return self._run(
            workspace,
            kind="roast",
            headline=f"Roasting {workspace.repo_id} (with love, and evidence):",
            tone="playful",
            **policy,
        )

    def compliment(self, workspace: EngineeringWorkspace, **policy: Any) -> DelightExperience:
        return self._run(
            workspace,
            kind="compliment",
            headline=f"Credit where due — {workspace.repo_id} did well:",
            tone="playful",
            **policy,
        )

    def wrapped(self, workspace: EngineeringWorkspace, **policy: Any) -> DelightExperience:
        return self._run(
            workspace,
            kind="wrapped",
            headline=f"{workspace.repo_id} — Engineering Wrapped",
            tone="educational",
            **policy,
        )

    def celebrate(self, workspace: EngineeringWorkspace, **policy: Any) -> DelightExperience:
        return self._run(
            workspace,
            kind="celebration",
            headline=f"Celebrating engineering progress on {workspace.repo_id}!",
            tone="playful",
            **policy,
        )
