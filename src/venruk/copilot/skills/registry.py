"""SkillRegistry (GA-10 v2.0)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.planner.models import PlannerResult
from venruk.copilot.skills.base import CopilotSkill, SkillDescriptor, SkillResult


class _PassthroughSkill(CopilotSkill):
    def __init__(self, skill_id: str, capability_id: str, name: str) -> None:
        self._desc = SkillDescriptor(skill_id=skill_id, capability_id=capability_id, name=name)

    @property
    def descriptor(self) -> SkillDescriptor:
        return self._desc

    def execute(self, context: Any, plan: PlannerResult) -> SkillResult:
        return SkillResult(prompt_hints={"intent": plan.intent})


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, CopilotSkill] = {}
        self._bindings: dict[str, list[str]] = {}

    @classmethod
    def with_defaults(cls) -> "SkillRegistry":
        reg = cls()
        defaults = [
            ("architecture_review", "architecture_review", "Architecture Review Skill"),
            ("architecture_comparison", "architecture_review", "Architecture Comparison Skill"),
            ("architecture_explanation", "architecture_review", "Architecture Explanation Skill"),
            ("architecture_migration", "architecture_review", "Architecture Migration Skill"),
            ("risk_explanation", "risk_explanation", "Risk Explanation Skill"),
            ("engineering_search", "engineering_search", "Engineering Search Skill"),
            ("historical_analysis", "historical_analysis", "Historical Analysis Skill"),
            ("recommendation_explanation", "recommendation_explanation", "Recommendation Skill"),
        ]
        for sid, cap, name in defaults:
            reg.register(_PassthroughSkill(sid, cap, name))
        return reg

    def register(self, skill: CopilotSkill) -> None:
        desc = skill.descriptor
        self._skills[desc.skill_id] = skill
        self._bindings.setdefault(desc.capability_id, []).append(desc.skill_id)

    def get(self, skill_id: str) -> CopilotSkill:
        if skill_id not in self._skills:
            raise KeyError(f"Unknown skill: {skill_id}")
        return self._skills[skill_id]

    def discover(self, capability_id: str | None = None) -> tuple[SkillDescriptor, ...]:
        if capability_id:
            ids = self._bindings.get(capability_id, [])
            return tuple(self._skills[i].descriptor for i in ids if i in self._skills)
        return tuple(s.descriptor for s in self._skills.values())

    def resolve_for_capability(self, capability_id: str, limit: int = 2) -> tuple[str, ...]:
        ids = self._bindings.get(capability_id, ())
        return tuple(ids[:limit])

    def execute_skills(
        self,
        skill_ids: tuple[str, ...],
        context: Any,
        plan: PlannerResult,
    ) -> list[SkillResult]:
        results: list[SkillResult] = []
        for sid in skill_ids:
            try:
                results.append(self.get(sid).execute(context, plan))
            except KeyError:
                continue
        return results

    def enable(self, skill_id: str) -> None:
        pass

    def disable(self, skill_id: str) -> None:
        pass
