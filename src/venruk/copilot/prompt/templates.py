"""Prompt templates registry."""
from __future__ import annotations

from venruk.copilot.prompt.models import PromptTemplate

SYSTEM = (
    "You are the Venruk Engineering Copilot. Answer ONLY from provided evidence. "
    "If evidence is insufficient, say you have no evidence. Never fabricate data."
)

TEMPLATES: dict[str, PromptTemplate] = {
    "general": PromptTemplate("general", "general", SYSTEM),
    "risk": PromptTemplate("risk", "risk", SYSTEM + " Focus on security risks."),
    "history": PromptTemplate("history", "history", SYSTEM + " Focus on trends and history."),
    "search": PromptTemplate("search", "search", SYSTEM + " Focus on search and capabilities."),
    "architecture": PromptTemplate("architecture", "architecture", SYSTEM + " Focus on architecture."),
}


def get_template(intent: str) -> PromptTemplate:
    return TEMPLATES.get(intent, TEMPLATES["general"])
