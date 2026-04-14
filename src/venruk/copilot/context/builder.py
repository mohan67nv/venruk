"""ContextBuilder — deterministic Gen1–Gen3 assembly (GA-10 v2.0)."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from venruk.copilot.context.compression import compress_summary, prioritize_slots
from venruk.copilot.context.learning import load_learning_context
from venruk.copilot.context.models import (
    CapabilityContext,
    ContextBudget,
    CopilotContext,
    EvidenceContext,
    HistoricalContext,
    LearningContext,
    OrganizationContext,
    RecommendationContext,
    RepositoryContext,
    RiskContext,
    TrendContext,
)
from venruk.copilot.context.organization import load_organization_context
from venruk.copilot.context.repository import load_repository_context
from venruk.copilot.planner.models import PlannerResult


class ContextBuilder:
    """Assemble context from Gen1–Gen3 public APIs — never bypass store/platform."""

    def build(
        self,
        query: str,
        plan: PlannerResult,
        platform_result: Any | None = None,
        *,
        fabric: Any | None = None,
        organization_id: str = "default",
        skill_hints: dict[str, Any] | None = None,
    ) -> CopilotContext:
        slots = prioritize_slots(tuple(r.slot for r in plan.context_requirements))
        repo_data = load_repository_context(platform_result) if "gen1.repository" in slots else {}
        org_data = load_organization_context(fabric) if "gen2.organization" in slots else {}
        learn_data = load_learning_context(organization_id) if "gen3.learning" in slots else {}

        summary = compress_summary({**repo_data, **org_data, **learn_data})
        refs: list[str] = []
        if repo_data.get("scan_id"):
            refs.append(str(repo_data["scan_id"]))

        ctx = CopilotContext(
            query=query,
            intent=plan.intent,
            plan_id=plan.plan_id,
            repository=RepositoryContext(content=repo_data, source_ids=tuple(refs), freshness=datetime.now(UTC)) if repo_data else None,
            organization=OrganizationContext(content=org_data) if org_data else None,
            learning=LearningContext(content=learn_data) if learn_data else None,
            evidence=EvidenceContext(content={"refs": refs}),
            capability=CapabilityContext(content={"capability_id": plan.capability_id}),
            risk=RiskContext(content={"finding_count": repo_data.get("finding_count", 0)}) if plan.intent == "risk" else None,
            trend=TrendContext(content=learn_data) if plan.intent == "history" else None,
            recommendation=RecommendationContext(content={"intent": plan.intent}),
            historical=HistoricalContext(content=learn_data) if plan.intent == "history" else None,
            evidence_refs=refs,
            platform_summary=summary,
            skill_hints=skill_hints or {},
            budget=ContextBudget(model_limit=plan.token_allocation.model_limit),
        )
        return ctx
