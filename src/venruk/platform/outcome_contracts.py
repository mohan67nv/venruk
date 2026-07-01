"""Outcome ingestion contracts — MRP-08 / AR AS9."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class OutcomeEvent:
    """Canonical Gen3 outcome event emitted by composition bridges."""

    organization_id: str
    recommendation_id: str
    recommendation_title: str
    outcome_type: str
    source: str
    evidence: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    recorded_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
