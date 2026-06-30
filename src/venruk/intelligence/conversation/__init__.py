"""
Conversation Intelligence — Business+ tier.

Grounded Q&A over the current EngineeringProjection snapshot.

Non-negotiable grounding contract:
- Every factual claim cites ≥1 evidence_ref from the snapshot
- Evidence refs validated against snapshot before including
- If answer not in snapshot: "I don't have that in the current scan."
- NEVER invents findings, scores, or metrics
- NEVER answers from model training data — only from snapshot

Gen6 upgrade: replace stub with LLM-backed assistant using grounded retrieval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class ConversationTurn:
    role: Literal["user", "assistant"]
    content: str
    evidence_refs: list[str]
    confidence: Literal["high", "medium", "low"]
    grounded: bool
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "content": self.content,
            "evidence_refs": self.evidence_refs,
            "confidence": self.confidence,
            "grounded": self.grounded,
            "timestamp": self.timestamp,
        }


class EngineeringAssistant:
    """
    Grounded Q&A assistant stub — Business+ tier.

    Gen6 upgrade: LLM-backed with snapshot-grounded retrieval.
    Today: returns a deterministic "not configured" response.
    """

    async def ask(
        self,
        question: str,
        projection: Any,
    ) -> ConversationTurn:
        from datetime import UTC, datetime
        return ConversationTurn(
            role="assistant",
            content="Conversational intelligence is not configured. Gen6 — AI provider required.",
            evidence_refs=[],
            confidence="high",
            grounded=False,
            timestamp=datetime.now(UTC).isoformat(),
        )

    async def suggest_followups(self, answer: ConversationTurn) -> list[str]:
        return []  # Gen6: suggest follow-up questions based on answer evidence
