"""
AI Brief — protocol and providers for engineering brief generation.

BriefProvider is the stable contract.
DeterministicBriefProvider is the current production implementation — rule-based,
always available, always explainable, zero AI dependency.
AIAugmentedBriefProvider is stubbed for Gen6 — every sentence must cite evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class BriefSection:
    heading: str
    body: str
    evidence_refs: list[str] = field(default_factory=list)
    confidence: Literal["high", "medium", "low"] = "high"


@dataclass(frozen=True)
class BriefResult:
    title: str
    profile: str
    sections: list[BriefSection]
    generated_by: str
    model_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "profile": self.profile,
            "sections": [
                {
                    "heading": s.heading,
                    "body": s.body,
                    "evidence_refs": s.evidence_refs,
                    "confidence": s.confidence,
                }
                for s in self.sections
            ],
            "generated_by": self.generated_by,
            "model_id": self.model_id,
        }


class BriefProvider:
    """
    Stable protocol for brief generation.

    Implementations must never invent findings not present in the snapshot.
    Every AI claim must carry ≥1 evidence_ref and a confidence score.
    """

    async def generate(
        self, workspace: EngineeringWorkspace, profile: str
    ) -> BriefResult:
        raise NotImplementedError


class DeterministicBriefProvider(BriefProvider):
    """
    Current production implementation — rule-based, deterministic, always available.

    Gen6 upgrade path: replace with AIAugmentedBriefProvider when AI provider
    is configured and evidence citation pipeline is validated.
    """

    async def generate(self, workspace: EngineeringWorkspace, profile: str) -> BriefResult:
        review = workspace.review
        status = review.status.value if review else "no-review"
        critical_count = sum(
            1
            for f in (workspace.findings or [])
            if getattr(f, "severity", None) and str(getattr(f, "severity", "")).lower() in {"critical", "high"}
        )
        findings_count = len(workspace.findings or [])

        sections = [
            BriefSection(
                heading="Status",
                body=f"Workspace review status: {status}. {findings_count} finding(s), {critical_count} critical/high.",
                evidence_refs=["review.status", "findings.count"],
            ),
        ]

        if critical_count > 0:
            sections.append(
                BriefSection(
                    heading="Action Required",
                    body=f"{critical_count} critical/high finding(s) require immediate attention.",
                    evidence_refs=["findings.severity"],
                )
            )

        return BriefResult(
            title=f"Engineering Brief — {profile}",
            profile=profile,
            sections=sections,
            generated_by="DeterministicBriefProvider",
            model_id=None,
        )


class AIAugmentedBriefProvider(BriefProvider):
    """
    Gen6 implementation — AI-augmented brief with evidence citation.

    Contract (non-negotiable):
    - Every sentence cites ≥1 evidence_ref from the snapshot.
    - Confidence score on every AI claim.
    - Falls back to DeterministicBriefProvider if AI unavailable.
    - Model identity logged with the brief (model_id field).
    - NEVER invents findings not in the snapshot.
    """

    def __init__(self) -> None:
        self._fallback = DeterministicBriefProvider()

    async def generate(self, workspace: EngineeringWorkspace, profile: str) -> BriefResult:
        raise NotImplementedError("Gen6 — AI provider not configured")
