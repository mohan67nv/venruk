"""Architecture skill pack (Part 6)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.planner.models import PlannerResult
from venruk.copilot.skills.base import CopilotSkill, SkillDescriptor, SkillResult


class _ArchitectureSkill(CopilotSkill):
    def __init__(self, skill_id: str, name: str, *, output_hint: str, evidence_filter: str) -> None:
        self._desc = SkillDescriptor(skill_id=skill_id, capability_id="architecture_review", name=name)
        self._output_hint = output_hint
        self._evidence_filter = evidence_filter

    @property
    def descriptor(self) -> SkillDescriptor:
        return self._desc

    def execute(self, context: Any, plan: PlannerResult) -> SkillResult:
        return SkillResult(
            prompt_hints={
                "intent": plan.intent,
                "output_format_hint": self._output_hint,
                "evidence_filter": self._evidence_filter,
            }
        )


class ArchitectureReviewSkill(_ArchitectureSkill):
    def __init__(self) -> None:
        super().__init__(
            "architecture_review",
            "Architecture Review Skill",
            output_hint="architecture_summary",
            evidence_filter="components",
        )


class ArchitectureComparisonSkill(_ArchitectureSkill):
    def __init__(self) -> None:
        super().__init__(
            "architecture_comparison",
            "Architecture Comparison Skill",
            output_hint="comparison_table",
            evidence_filter="dependencies",
        )


class ArchitectureExplanationSkill(_ArchitectureSkill):
    def __init__(self) -> None:
        super().__init__(
            "architecture_explanation",
            "Architecture Explanation Skill",
            output_hint="narrative",
            evidence_filter="entities",
        )


class ArchitectureMigrationSkill(_ArchitectureSkill):
    def __init__(self) -> None:
        super().__init__(
            "architecture_migration",
            "Architecture Migration Skill",
            output_hint="migration_plan",
            evidence_filter="impact",
        )
