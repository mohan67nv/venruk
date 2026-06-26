"""Planner models (GA-10 v2.0 frozen)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ContextRequirement:
    slot: str  # gen1.repository | gen2.organization | gen3.learning
    priority: int = 1


@dataclass(frozen=True)
class ToolCall:
    tool_id: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TokenAllocation:
    model_limit: int = 4096
    system_tokens: int = 512
    history_tokens: int = 512
    repository_tokens: int = 1024
    organization_tokens: int = 1024
    learning_tokens: int = 512
    response_reserve: int = 512


@dataclass(frozen=True)
class EvidenceRequirements:
    min_citations: int = 1
    require_platform_result: bool = True


@dataclass(frozen=True)
class ProviderRequirements:
    provider_id: str = "auto"
    min_context_window: int = 4096
    require_offline: bool = False
    residency: str = ""


@dataclass(frozen=True)
class PlannerDiagnostics:
    classification_method: str = "deterministic"
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PlannerResult:
    plan_id: str
    intent: str
    capability_id: str
    skill_ids: tuple[str, ...]
    context_requirements: tuple[ContextRequirement, ...]
    tool_calls: tuple[ToolCall, ...]
    token_allocation: TokenAllocation
    evidence_requirements: EvidenceRequirements
    provider_requirements: ProviderRequirements
    diagnostics: PlannerDiagnostics = field(default_factory=PlannerDiagnostics)
