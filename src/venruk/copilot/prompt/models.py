"""Prompt models."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PromptTemplate:
    template_id: str
    intent: str
    system_prompt: str
    max_evidence_items: int = 10


@dataclass
class PromptEvidence:
    refs: tuple[str, ...] = ()
    summary: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptContext:
    query: str
    intent: str
    evidence: PromptEvidence
    skill_hints: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptBudget:
    max_tokens: int = 4096
    used: int = 0


@dataclass
class PromptDiagnostics:
    template_id: str = ""
    token_estimate: int = 0


@dataclass
class PromptMetrics:
    assembly_count: int = 0
