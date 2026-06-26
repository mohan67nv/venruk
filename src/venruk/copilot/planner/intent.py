"""Deterministic intent classification."""
from __future__ import annotations


def classify_intent(query: str) -> str:
    q = query.lower()
    if "depend" in q or "impact" in q or "blast" in q:
        return "dependency"
    if "risk" in q or "security" in q or "vulner" in q:
        return "risk"
    if "history" in q or "trend" in q or "changed" in q:
        return "history"
    if "duplicate" in q or "capability" in q or "search" in q or "find" in q:
        return "search"
    if "architect" in q or "design" in q:
        return "architecture"
    if "recommend" in q or "why" in q:
        return "recommendation"
    if "compliance" in q or "soc2" in q or "gdpr" in q:
        return "compliance"
    if "owner" in q or "team" in q:
        return "ownership"
    return "general"
