"""Canonical vs derived object classification — Face architecture freeze v3."""
from __future__ import annotations

from enum import Enum


class ObjectKind(str, Enum):
    """Persistence classification for Face pipeline objects."""

    CANONICAL = "canonical"
    DERIVED = "derived"


# Canonical — may be persisted (Phase 6 slots reserved on snapshot)
CANONICAL_TYPES = frozenset(
    {
        "finding",
        "scan",
        "intelligence_snapshot",
        "engineering_workspace",
        "trend_metadata",
        "scan_metadata",
    }
)

# Derived — never persisted; regenerate from canonical
DERIVED_TYPES = frozenset(
    {
        "repository_health",
        "architecture_score",
        "risk_score",
        "engineering_momentum",
        "ai_summary",
        "dashboard_card",
        "pr_review",
        "markdown_export",
        "sarif_export",
        "pdf_export",
        "terminal_view",
        "executive_view",
        "engineering_view",
        "security_view",
        "compliance_view",
        "view_dto",
        "read_model",
    }
)
