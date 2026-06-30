"""
Y36 — Conversational Intelligence (Capability 4).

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
from datetime import UTC, datetime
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


# ── Keyword-to-snapshot-field mapping ─────────────────────────────────────────
# Maps question keywords → projection field paths + human-readable labels.
_QUESTION_MAP: list[tuple[frozenset[str], str, str]] = [
    (
        frozenset({"critical", "critical findings", "critical issues"}),
        "repository_summary.critical_count",
        "critical findings",
    ),
    (
        frozenset({"security", "security score", "score"}),
        "repository_summary.security_score",
        "security score",
    ),
    (
        frozenset({"risk", "risk score", "overall"}),
        "repository_summary.overall_score",
        "overall risk score",
    ),
    (
        frozenset({"finding", "findings", "issues", "vulnerabilities", "vulnerability"}),
        "findings.count",
        "total findings",
    ),
    (
        frozenset({"debt", "tech debt", "technical debt"}),
        "workspace.tech_debt_score",
        "technical debt score",
    ),
    (
        frozenset({"module", "attack", "attack surface", "reachable"}),
        "repository_summary.attack_surface",
        "attack surface",
    ),
]


def _get_nested(obj: Any, path: str) -> Any:
    """Walk dot-separated path in a dict/object."""
    parts = path.split(".")
    for part in parts:
        if isinstance(obj, dict):
            obj = obj.get(part)
        else:
            obj = getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def _answer_from_projection(question: str, projection: Any) -> tuple[str, list[str], bool]:
    """
    Deterministic snapshot-grounded answer.
    Returns (answer_text, evidence_refs, grounded).
    """
    q_lower = question.lower()

    matches: list[tuple[str, str, Any]] = []
    for keywords, field_path, label in _QUESTION_MAP:
        if any(kw in q_lower for kw in keywords):
            value = _get_nested(projection, field_path)
            if value is not None:
                matches.append((field_path, label, value))

    if not matches:
        return (
            "I don't have that in the current scan. "
            "Ask about findings, security score, risk score, or technical debt.",
            [],
            False,
        )

    # Build a grounded answer from matched fields
    parts: list[str] = []
    refs: list[str] = []
    for path, label, value in matches:
        parts.append(f"{label}: {value}")
        refs.append(path)

    answer = "Based on the current scan — " + "; ".join(parts) + "."
    return answer, refs, True


def _suggest_followups(answer: ConversationTurn) -> list[str]:
    suggestions = [
        "Which module has the most critical findings?",
        "What should we focus on this sprint?",
        "How has our security score changed over time?",
    ]
    if not answer.grounded:
        return ["Show me all findings.", "What is the current security score?"]
    return suggestions[:2]


class EngineeringAssistant:
    """
    Y36 — Grounded Q&A assistant (Capability 4: Conversational Intelligence).

    Answers questions by looking up fields in the current projection snapshot.
    Every answer cites evidence_refs. If not in snapshot, says so explicitly.

    Gen6 upgrade: LLM-backed with snapshot-grounded retrieval (ModelRouter).
    """

    async def ask(
        self,
        question: str,
        projection: Any,
    ) -> ConversationTurn:
        answer_text, evidence_refs, grounded = _answer_from_projection(question, projection)
        confidence: Literal["high", "medium", "low"] = (
            "high" if grounded and evidence_refs else "low"
        )
        # Ensure at least one evidence ref for the turn
        if not evidence_refs:
            evidence_refs = ["snapshot.not_found"]

        return ConversationTurn(
            role="assistant",
            content=answer_text,
            evidence_refs=evidence_refs,
            confidence=confidence,
            grounded=grounded,
            timestamp=datetime.now(UTC).isoformat(),
        )

    async def suggest_followups(self, answer: ConversationTurn) -> list[str]:
        return _suggest_followups(answer)
