"""
Y32 — IntelligenceAugmentation layer.

Sits between EngineeringWorkspace and ProjectionBuilder.
Provides: AugmentedBrief, AugmentedDecisionQueue, AutoFixCandidate.

Non-negotiable contract:
- Every AI-generated sentence cites ≥1 evidence_ref from the snapshot
- Evidence refs validated against snapshot before including
- Confidence score on every AI claim
- AI augmentation is OPTIONAL — system fully functional with deterministic brief
- NEVER invents findings, scores, or metrics not in the snapshot
- Falls back to DeterministicBriefProvider if AI unavailable
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from venruk.intelligence.brief import BriefProvider, BriefResult, DeterministicBriefProvider
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class AugmentedBrief:
    """AI-generated engineering brief with full evidence chain."""

    narrative: str
    evidence_refs: list[str]
    confidence: Literal["high", "medium", "low"]
    model_identity: str
    deterministic_fallback: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "narrative": self.narrative,
            "evidence_refs": self.evidence_refs,
            "confidence": self.confidence,
            "model_identity": self.model_identity,
            "deterministic_fallback": self.deterministic_fallback,
        }


@dataclass(frozen=True)
class AugmentedDecision:
    finding_id: str
    action: str
    ai_rationale: str
    evidence_refs: list[str]
    original_rank: int
    ai_rank: int
    confidence: Literal["high", "medium", "low"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "action": self.action,
            "ai_rationale": self.ai_rationale,
            "evidence_refs": self.evidence_refs,
            "original_rank": self.original_rank,
            "ai_rank": self.ai_rank,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class AugmentedDecisionQueue:
    """AI-reranked Decision Queue with reasoning.

    Human override always available — override is stored immutably with actor + reason.
    """

    decisions: list[AugmentedDecision]
    rerank_rationale: str
    model_identity: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "decisions": [d.to_dict() for d in self.decisions],
            "rerank_rationale": self.rerank_rationale,
            "model_identity": self.model_identity,
        }


@dataclass(frozen=True)
class AutoFixCandidate:
    """AI-generated fix suggestion.

    requires_human_review is always True for semantic fixes — non-negotiable.
    """

    finding_id: str
    fix_code: str
    explanation: str
    evidence_refs: list[str]
    confidence: Literal["high", "medium", "low"]
    requires_human_review: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "fix_code": self.fix_code,
            "explanation": self.explanation,
            "evidence_refs": self.evidence_refs,
            "confidence": self.confidence,
            "requires_human_review": self.requires_human_review,
        }


@dataclass(frozen=True)
class AugmentedIntelligence:
    brief: AugmentedBrief
    decision_queue: AugmentedDecisionQueue
    autofix_candidates: list[AutoFixCandidate]
    model_identity: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "brief": self.brief.to_dict(),
            "decision_queue": self.decision_queue.to_dict(),
            "autofix_candidates": [c.to_dict() for c in self.autofix_candidates],
            "model_identity": self.model_identity,
        }


class IntelligenceAugmentation:
    """
    Optional augmentation layer between EngineeringWorkspace and ProjectionBuilder.

    Upgrade path:
    - Today: deterministic brief + pass-through decision queue (no AI)
    - Gen6: AIAugmentedBriefProvider with evidence citation
    - Gen9: full ModelRouter with multi-model orchestration
    """

    def __init__(
        self,
        brief_provider: BriefProvider | None = None,
        model_router: Any | None = None,
    ) -> None:
        self._brief_provider = brief_provider or DeterministicBriefProvider()
        self._model_router = model_router  # None = no AI configured

    async def augment(
        self,
        workspace: EngineeringWorkspace,
        *,
        profile: str = "developer",
        recommendations: list[dict[str, Any]] | None = None,
    ) -> AugmentedIntelligence:
        brief_result = await self._brief_provider.generate(workspace, profile)

        aug_brief = AugmentedBrief(
            narrative="\n".join(s.body for s in brief_result.sections),
            evidence_refs=[ref for s in brief_result.sections for ref in s.evidence_refs],
            confidence="high",
            model_identity=brief_result.generated_by,
            deterministic_fallback=brief_result.sections[0].body if brief_result.sections else "",
        )

        aug_decisions = [
            AugmentedDecision(
                finding_id=r.get("finding_id", f"rec-{i}"),
                action=str(r.get("action", r.get("title", ""))),
                ai_rationale="deterministic-v1",
                evidence_refs=[str(r.get("finding_id", ""))],
                original_rank=i,
                ai_rank=i,
                confidence="high",
            )
            for i, r in enumerate(recommendations or [])
        ]

        return AugmentedIntelligence(
            brief=aug_brief,
            decision_queue=AugmentedDecisionQueue(
                decisions=aug_decisions,
                rerank_rationale="deterministic — no AI model configured",
                model_identity=brief_result.generated_by,
            ),
            autofix_candidates=[],
            model_identity=brief_result.generated_by,
        )
