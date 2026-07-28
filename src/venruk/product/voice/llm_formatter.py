"""DDE LLM Formatter (§69) — applies personality/tone WITHOUT altering facts.

The formatter is deterministic at MVP (no live LLM call): it wraps verified
engineering facts in a selected tone while preserving every fact, confidence, and
piece of terminology. Spec §69: "The formatter SHALL never modify engineering
conclusions." Gen6 replaces the deterministic templating with an LLM-backed
implementation behind the same contract.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

LLM_FORMATTER_VERSION = "dde-llm-formatter/1.0"


@dataclass(frozen=True)
class FormattedNarrative:
    text: str
    tone: str
    facts: tuple[str, ...]           # preserved verbatim from evidence
    confidence: float
    version: str = LLM_FORMATTER_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "tone": self.tone,
            "facts": list(self.facts),
            "confidence": self.confidence,
            "version": self.version,
        }


_TONE_PREFIX = {
    "professional": "",
    "playful": "Alright, engineering story time — ",
    "educational": "Here's what the evidence shows, and why it matters: ",
}


class LLMFormatter:
    """Deterministic MVP formatter — fact-preserving (§69)."""

    def format(
        self,
        *,
        headline: str,
        facts: tuple[str, ...],
        tone: str = "professional",
        confidence: float = 1.0,
    ) -> FormattedNarrative:
        prefix = _TONE_PREFIX.get(tone, "")
        # Facts are preserved verbatim and appended — never rewritten.
        fact_lines = "\n".join(f"- {fact}" for fact in facts)
        text = f"{prefix}{headline}\n{fact_lines}".strip()
        return FormattedNarrative(
            text=text,
            tone=tone,
            facts=facts,
            confidence=confidence,
        )
