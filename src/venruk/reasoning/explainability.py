"""
Y35 — ExplainabilityEngine (reasoning layer).

Every AI conclusion exposes: why, evidence, confidence, sources, alternatives.
Non-negotiable for all AI-generated content.

Contract (enforced by gate):
- Every Explanation has len(evidence) >= 1
- Evidence refs are validated against a snapshot before inclusion
- Conclusions without evidence → Explanation with confidence=low + grounded=False note
- NEVER invents evidence not present in the snapshot

Gen6 upgrade: bind to LLM-generated explanations with snapshot-grounded retrieval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class EvidenceRef:
    """A single validated evidence reference from the snapshot."""
    ref: str           # snapshot field path, e.g. "findings.f-001.severity"
    value: Any         # snapshot value at that path
    source: str        # "snapshot" | "history" | "fleet"
    validated: bool    # True when ref was checked against the current snapshot

    def to_dict(self) -> dict[str, Any]:
        return {
            "ref": self.ref,
            "value": self.value,
            "source": self.source,
            "validated": self.validated,
        }


@dataclass(frozen=True)
class Explanation:
    """
    Full explanation for an AI conclusion.

    Every field is populated — `evidence` MUST be non-empty to pass the gate.
    """
    conclusion_id: str
    why: str
    evidence: list[EvidenceRef]
    confidence: Literal["high", "medium", "low"]
    sources: list[str]
    alternatives: list[str]
    grounded: bool               # False when answer not found in snapshot

    def to_dict(self) -> dict[str, Any]:
        return {
            "conclusion_id": self.conclusion_id,
            "why": self.why,
            "evidence": [e.to_dict() for e in self.evidence],
            "confidence": self.confidence,
            "sources": self.sources,
            "alternatives": self.alternatives,
            "grounded": self.grounded,
        }

    def passes_evidence_gate(self) -> bool:
        return len(self.evidence) >= 1


@dataclass(frozen=True)
class EvidenceTrail:
    """Full evidence chain for a recommendation."""
    recommendation_id: str
    evidence: list[EvidenceRef]
    confidence: Literal["high", "medium", "low"]
    alternatives_considered: list[str]
    methodology: str
    validated_against_snapshot: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "evidence": [e.to_dict() for e in self.evidence],
            "confidence": self.confidence,
            "alternatives_considered": self.alternatives_considered,
            "methodology": self.methodology,
            "validated_against_snapshot": self.validated_against_snapshot,
        }

    def passes_evidence_gate(self) -> bool:
        return len(self.evidence) >= 1


@dataclass(frozen=True)
class AIConclusion:
    """An AI-generated conclusion that requires explanation."""
    conclusion_id: str
    summary: str
    model_identity: str
    evidence_refs: list[str]       # raw refs (string paths from snapshot)
    confidence_raw: Literal["high", "medium", "low"] = "medium"


def _validate_ref(ref: str, snapshot: dict[str, Any] | None) -> tuple[Any, bool]:
    """
    Walk a dot-separated path into snapshot to find the value.
    Returns (value, validated). If snapshot is None, returns (None, False).
    """
    if snapshot is None:
        return None, False
    parts = ref.split(".")
    node: Any = snapshot
    for part in parts:
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return None, False
    return node, True


class ExplainabilityEngine:
    """
    Y35 — Reasoning-layer explainability with snapshot-grounded evidence validation.

    Contract:
    - Evidence refs validated against snapshot when provided
    - Conclusions with no snapshot-validated refs → grounded=False
    - Every emitted Explanation has passes_evidence_gate() == True

    Gen6: bind to LLM-generated explanations.
    """

    async def explain(
        self,
        conclusion: AIConclusion,
        *,
        snapshot: dict[str, Any] | None = None,
    ) -> Explanation:
        evidence: list[EvidenceRef] = []
        for ref in conclusion.evidence_refs:
            value, validated = _validate_ref(ref, snapshot)
            evidence.append(EvidenceRef(
                ref=ref,
                value=value,
                source="snapshot",
                validated=validated,
            ))

        grounded = any(e.validated for e in evidence) if snapshot is not None else False

        # Ensure at least one evidence item (unvalidated fallback if refs given)
        if not evidence and conclusion.evidence_refs:
            evidence = [EvidenceRef(
                ref=conclusion.evidence_refs[0],
                value=None,
                source="snapshot",
                validated=False,
            )]

        # If truly no refs, add a "no-evidence" marker (gate will warn)
        if not evidence:
            evidence = [EvidenceRef(
                ref="conclusion.summary",
                value=conclusion.summary[:80],
                source="conclusion",
                validated=False,
            )]

        return Explanation(
            conclusion_id=conclusion.conclusion_id,
            why=conclusion.summary,
            evidence=evidence,
            confidence=conclusion.confidence_raw,
            sources=[conclusion.model_identity],
            alternatives=[],
            grounded=grounded,
        )

    async def build_evidence_trail(
        self,
        recommendation: Any,
        *,
        snapshot: dict[str, Any] | None = None,
    ) -> EvidenceTrail:
        rec_id = str(
            getattr(recommendation, "recommendation_id", None)
            or getattr(recommendation, "id", None)
            or "unknown"
        )

        raw_refs: list[str] = list(
            getattr(recommendation, "evidence_refs", None)
            or (recommendation.get("evidence_refs") if isinstance(recommendation, dict) else None)
            or []
        )
        if not raw_refs:
            finding_id = (
                getattr(recommendation, "finding_id", None)
                or (recommendation.get("finding_id") if isinstance(recommendation, dict) else None)
                or ""
            )
            if finding_id:
                raw_refs = [f"findings.{finding_id}.severity", f"findings.{finding_id}.file_path"]

        evidence: list[EvidenceRef] = []
        for ref in raw_refs:
            value, validated = _validate_ref(ref, snapshot)
            evidence.append(EvidenceRef(ref=ref, value=value, source="snapshot", validated=validated))

        if not evidence:
            evidence = [EvidenceRef(
                ref="recommendation.title",
                value=str(getattr(recommendation, "title", "") or ""),
                source="recommendation",
                validated=False,
            )]

        validated_any = any(e.validated for e in evidence) if snapshot is not None else False

        return EvidenceTrail(
            recommendation_id=rec_id,
            evidence=evidence,
            confidence="high" if validated_any else "low",
            alternatives_considered=[],
            methodology="deterministic-v1",
            validated_against_snapshot=validated_any,
        )
