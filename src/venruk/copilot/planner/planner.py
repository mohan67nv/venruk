"""CopilotPlanner — orchestrates before context assembly (GA-10 v2.0)."""
from __future__ import annotations

import uuid

from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.planner.intent import classify_intent
from venruk.copilot.planner.models import (
    ContextRequirement,
    EvidenceRequirements,
    PlannerDiagnostics,
    PlannerResult,
    ProviderRequirements,
    TokenAllocation,
    ToolCall,
)
from venruk.copilot.skills.registry import SkillRegistry
from venruk.copilot.tools.registry import ToolRegistry


_INTENT_CAPABILITY_MAP: dict[str, str] = {
    "dependency": "impact_analysis",
    "risk": "risk_explanation",
    "history": "historical_analysis",
    "trend": "trend_analysis",
    "search": "engineering_search",
    "architecture": "architecture_review",
    "recommendation": "recommendation_explanation",
    "compliance": "compliance_query",
    "ownership": "ownership_query",
    "general": "capability_discovery",
}


class CopilotPlanner:
    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
        tool_registry: ToolRegistry | None = None,
    ) -> None:
        self._capabilities = capability_registry or CapabilityRegistry.with_defaults()
        self._skills = skill_registry or SkillRegistry.with_defaults()
        self._tools = tool_registry or ToolRegistry.with_mcp_defaults()

    def plan(self, query: str, *, token_limit: int = 4096) -> PlannerResult:
        intent = classify_intent(query)
        capability_id = _INTENT_CAPABILITY_MAP.get(intent, "capability_discovery")
        if not self._capabilities.has(capability_id):
            capability_id = "recommendation_explanation"

        cap = self._capabilities.get(capability_id)
        skill_ids = self._skills.resolve_for_capability(capability_id, limit=2)
        desc = cap.descriptor

        context_requirements = tuple(
            ContextRequirement(slot=s, priority=i + 1)
            for i, s in enumerate(desc.required_context)
        ) or (
            ContextRequirement("gen1.repository", 1),
            ContextRequirement("gen2.organization", 2),
        )

        tool_calls: tuple[ToolCall, ...] = ()
        q = query.lower()
        if "health" in q or "fleet" in q:
            tool_calls = (ToolCall("venruk_fleet_health", {}),)
        elif "scan" in q or "latest" in q:
            tool_calls = (ToolCall("venruk_latest_scan", {}),)
        elif "policy" in q:
            tool_calls = (ToolCall("venruk_policy_evaluate", {}),)

        reserve = max(256, token_limit // 8)
        allocatable = token_limit - reserve - 512
        repo = allocatable // 3
        org = allocatable // 3
        learn = allocatable - repo - org

        registry_versions = tuple(f"{c.capability_id}@{c.version}" for c in self._capabilities.discover())

        return PlannerResult(
            plan_id=str(uuid.uuid4()),
            intent=intent,
            capability_id=capability_id,
            skill_ids=skill_ids,
            context_requirements=context_requirements,
            tool_calls=tool_calls,
            token_allocation=TokenAllocation(
                model_limit=token_limit,
                repository_tokens=repo,
                organization_tokens=org,
                learning_tokens=learn,
                response_reserve=reserve,
            ),
            evidence_requirements=EvidenceRequirements(),
            provider_requirements=ProviderRequirements(min_context_window=token_limit),
            diagnostics=PlannerDiagnostics(
                classification_method="deterministic",
                notes=registry_versions,
            ),
        )

    @property
    def tool_registry(self) -> ToolRegistry:
        return self._tools
