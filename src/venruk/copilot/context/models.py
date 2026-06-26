"""Context slot models."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class ContextSlot:
    slot_type: str
    content: dict[str, Any] = field(default_factory=dict)
    source_ids: tuple[str, ...] = ()
    freshness: datetime | None = None


@dataclass
class RepositoryContext(ContextSlot):
    slot_type: str = "gen1.repository"


@dataclass
class OrganizationContext(ContextSlot):
    slot_type: str = "gen2.organization"


@dataclass
class LearningContext(ContextSlot):
    slot_type: str = "gen3.learning"


@dataclass
class EvidenceContext(ContextSlot):
    slot_type: str = "evidence"


@dataclass
class CapabilityContext(ContextSlot):
    slot_type: str = "capability"


@dataclass
class RiskContext(ContextSlot):
    slot_type: str = "risk"


@dataclass
class TrendContext(ContextSlot):
    slot_type: str = "trend"


@dataclass
class RecommendationContext(ContextSlot):
    slot_type: str = "recommendation"


@dataclass
class HistoricalContext(ContextSlot):
    slot_type: str = "historical"


@dataclass
class ContextBudget:
    model_limit: int = 4096
    used_tokens: int = 0

    @property
    def remaining(self) -> int:
        return max(0, self.model_limit - self.used_tokens)


@dataclass
class CopilotContext:
    query: str
    intent: str = "general"
    plan_id: str = ""
    repository: RepositoryContext | None = None
    organization: OrganizationContext | None = None
    learning: LearningContext | None = None
    evidence: EvidenceContext | None = None
    capability: CapabilityContext | None = None
    risk: RiskContext | None = None
    trend: TrendContext | None = None
    recommendation: RecommendationContext | None = None
    historical: HistoricalContext | None = None
    evidence_refs: list[str] = field(default_factory=list)
    platform_summary: dict[str, Any] = field(default_factory=dict)
    skill_hints: dict[str, Any] = field(default_factory=dict)
    budget: ContextBudget = field(default_factory=ContextBudget)
