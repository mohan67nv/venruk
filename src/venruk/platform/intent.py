"""
Y33 — User Intent Classification.

Maps user context (query text, current mode, history, tenant tier) to a
classified UserIntent. The intent drives the AdaptiveCompositionEngine to
reorder and filter widgets for the current session.

Intent classification today: keyword + mode heuristic (deterministic-v1).
Gen6 upgrade: replace with LLM intent classification (grounded, no hallucination).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Literal


UserIntentKind = Literal[
    "triage",           # fix critical issues now
    "review",           # understand current state
    "investigate",      # deep-dive into a specific area
    "plan",             # plan sprint / next actions
    "monitor",          # watch for changes
    "report",           # generate executive / compliance report
    "remediate",        # apply fixes
    "unknown",
]


@dataclass(frozen=True)
class UserIntent:
    kind: UserIntentKind
    confidence: Literal["high", "medium", "low"]
    signal: str                    # one-line human-readable reason
    preferred_modes: list[str]     # ordered by relevance
    widget_boost: list[str]        # widget slugs to surface higher
    widget_suppress: list[str]     # widget slugs to move lower

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "confidence": self.confidence,
            "signal": self.signal,
            "preferred_modes": self.preferred_modes,
            "widget_boost": self.widget_boost,
            "widget_suppress": self.widget_suppress,
        }


# ── Intent → widget layout hints ─────────────────────────────────────────────

_INTENT_WIDGET_BOOST: dict[UserIntentKind, list[str]] = {
    "triage": [
        "decision-queue", "risk-delta", "security-brief", "security-reachability",
        "hotspot", "dependencies",
    ],
    "review": [
        "engineering-brief", "health-dimensions", "risk-trends",
        "tech-debt-categories", "engineering-progress",
    ],
    "investigate": [
        "hotspot", "security-reachability", "risk-distribution",
        "findings-by-file", "engineering-brief",
    ],
    "plan": [
        "decision-queue", "engineering-progress", "tech-debt-timeline",
        "roi-recommendations", "tech-debt-categories",
    ],
    "monitor": [
        "indicator-strip", "risk-delta", "trend-chart", "risk-trends",
    ],
    "report": [
        "portfolio", "cto_score", "policy_results", "benchmark_score",
        "health-dimensions",
    ],
    "remediate": [
        "decision-queue", "security-reachability", "dependencies", "hotspot",
    ],
    "unknown": [],
}

_INTENT_PREFERRED_MODES: dict[UserIntentKind, list[str]] = {
    "triage": ["engineering", "security"],
    "review": ["engineering", "executive"],
    "investigate": ["security", "repository", "engineering"],
    "plan": ["engineering", "trends"],
    "monitor": ["engineering", "fleet"],
    "report": ["executive", "compliance", "benchmarks"],
    "remediate": ["security", "engineering"],
    "unknown": ["engineering"],
}

# ── Keyword patterns for deterministic classification ─────────────────────────

_PATTERNS: list[tuple[UserIntentKind, re.Pattern[str]]] = [
    ("triage",     re.compile(r"\b(fix|critical|urgent|block|now|asap|triage)\b", re.I)),
    ("remediate",  re.compile(r"\b(remediati|autofix|auto.fix|patch|apply.fix)\b", re.I)),
    ("investigate",re.compile(r"\b(why|how|investigate|deep.?dive|detail|explain|root.cause)\b", re.I)),
    ("plan",       re.compile(r"\b(plan|sprint|next|priorit|roadmap|this.week|schedule)\b", re.I)),
    ("report",     re.compile(r"\b(report|export|executive|board|compliance|pdf|summary)\b", re.I)),
    ("monitor",    re.compile(r"\b(watch|monitor|track|live|alert|notify)\b", re.I)),
    ("review",     re.compile(r"\b(review|status|overview|dashboard|show|what|current)\b", re.I)),
]

_MODE_DEFAULT_INTENT: dict[str, UserIntentKind] = {
    "engineering": "review",
    "security":    "investigate",
    "executive":   "report",
    "compliance":  "report",
    "trends":      "monitor",
    "fleet":       "monitor",
    "repository":  "investigate",
    "platform":    "review",
    "benchmarks":  "report",
    "workflow":    "plan",
}


class UserIntentClassifier:
    """
    Classify user intent from natural language query + current mode.

    Today: deterministic keyword heuristics (deterministic-v1).
    Gen6 upgrade: LLM-based intent classification with snapshot grounding.
    """

    def classify(
        self,
        *,
        query: str = "",
        current_mode: str = "engineering",
        history: list[str] | None = None,
    ) -> UserIntent:
        kind = self._classify_from_text(query)
        confidence: Literal["high", "medium", "low"]
        signal: str

        if kind is not None:
            confidence = "high"
            signal = f"keyword-match in query '{query[:40]}'"
        else:
            kind = _MODE_DEFAULT_INTENT.get(current_mode, "unknown")
            confidence = "medium" if current_mode in _MODE_DEFAULT_INTENT else "low"
            signal = f"mode-default for '{current_mode}'"

        return UserIntent(
            kind=kind,
            confidence=confidence,
            signal=signal,
            preferred_modes=_INTENT_PREFERRED_MODES.get(kind, ["engineering"]),
            widget_boost=_INTENT_WIDGET_BOOST.get(kind, []),
            widget_suppress=[],
        )

    def _classify_from_text(self, text: str) -> UserIntentKind | None:
        if not text.strip():
            return None
        for kind, pattern in _PATTERNS:
            if pattern.search(text):
                return kind
        return None
