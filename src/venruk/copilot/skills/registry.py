"""SkillRegistry (GA-10 v2.0)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.models import SkillLifecycle
from venruk.copilot.planner.models import PlannerResult
from venruk.copilot.skills.architecture import (
    ArchitectureComparisonSkill,
    ArchitectureExplanationSkill,
    ArchitectureMigrationSkill,
    ArchitectureReviewSkill,
)
from venruk.copilot.skills.base import CopilotSkill, SkillDescriptor, SkillResult
from venruk.copilot.skills.metadata import SkillMetadata


class _GenericSkill(CopilotSkill):
    def __init__(self, skill_id: str, capability_id: str, name: str) -> None:
        self._desc = SkillDescriptor(skill_id=skill_id, capability_id=capability_id, name=name)

    @property
    def descriptor(self) -> SkillDescriptor:
        return self._desc

    def execute(self, context: Any, plan: PlannerResult) -> SkillResult:
        return SkillResult(prompt_hints={"intent": plan.intent, "evidence_filter": "default"})


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, CopilotSkill] = {}
        self._bindings: dict[str, list[str]] = {}
        self._lifecycle: dict[str, SkillLifecycle] = {}
        self._dependencies: dict[str, tuple[str, ...]] = {}

    @classmethod
    def with_defaults(cls) -> "SkillRegistry":
        reg = cls()
        for skill in (
            ArchitectureReviewSkill(),
            ArchitectureComparisonSkill(),
            ArchitectureExplanationSkill(),
            ArchitectureMigrationSkill(),
            _GenericSkill("risk_explanation", "risk_explanation", "Risk Explanation Skill"),
            _GenericSkill("engineering_search", "engineering_search", "Engineering Search Skill"),
            _GenericSkill("historical_analysis", "historical_analysis", "Historical Analysis Skill"),
            _GenericSkill("recommendation_explanation", "recommendation_explanation", "Recommendation Skill"),
        ):
            reg.register(skill)
        return reg

    def register(self, skill: CopilotSkill, *, dependencies: tuple[str, ...] = ()) -> None:
        desc = skill.descriptor
        for dep in dependencies:
            if dep not in self._skills:
                raise ValueError(f"Missing skill dependency: {dep}")
        self._skills[desc.skill_id] = skill
        self._lifecycle[desc.skill_id] = SkillLifecycle.ACTIVE
        self._dependencies[desc.skill_id] = dependencies
        self.bind(desc.capability_id, desc.skill_id)

    def get(self, skill_id: str) -> CopilotSkill:
        if skill_id not in self._skills:
            raise KeyError(f"Unknown skill: {skill_id}")
        if self._lifecycle.get(skill_id) == SkillLifecycle.DISABLED:
            raise KeyError(f"Skill disabled: {skill_id}")
        return self._skills[skill_id]

    def discover(self, capability_id: str | None = None) -> tuple[SkillMetadata, ...]:
        if capability_id:
            ids = self._bindings.get(capability_id, [])
            return tuple(
                self._skills[i].descriptor
                for i in ids
                if i in self._skills and self._lifecycle.get(i) != SkillLifecycle.DISABLED
            )
        return tuple(
            s.descriptor for sid, s in self._skills.items() if self._lifecycle.get(sid) != SkillLifecycle.DISABLED
        )

    def bind(self, capability_id: str, skill_id: str) -> None:
        if skill_id not in self._skills:
            raise KeyError(skill_id)
        ids = self._bindings.setdefault(capability_id, [])
        if skill_id not in ids:
            ids.append(skill_id)

    def enable(self, skill_id: str) -> None:
        if skill_id not in self._skills:
            raise KeyError(skill_id)
        self._lifecycle[skill_id] = SkillLifecycle.ACTIVE

    def disable(self, skill_id: str) -> None:
        if skill_id not in self._skills:
            raise KeyError(skill_id)
        self._lifecycle[skill_id] = SkillLifecycle.DISABLED

    def resolve_dependencies(self, skill_id: str) -> tuple[str, ...]:
        return self._dependencies.get(skill_id, ())

    def resolve_for_capability(self, capability_id: str, limit: int = 2) -> tuple[str, ...]:
        ids = self._bindings.get(capability_id, ())
        active = tuple(i for i in ids if self._lifecycle.get(i, SkillLifecycle.ACTIVE) == SkillLifecycle.ACTIVE)
        return active[:limit]

    def execute_skills(
        self,
        skill_ids: tuple[str, ...],
        context: Any,
        plan: PlannerResult,
    ) -> list[SkillResult]:
        results: list[SkillResult] = []
        for sid in skill_ids:
            for dep in self.resolve_dependencies(sid):
                try:
                    results.append(self.get(dep).execute(context, plan))
                except KeyError:
                    continue
            try:
                results.append(self.get(sid).execute(context, plan))
            except KeyError:
                continue
        return results
