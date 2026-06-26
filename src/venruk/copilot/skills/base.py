"""Skill base types — HOW workflows run within capabilities."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from venruk.copilot.models import SkillLifecycle
from venruk.copilot.planner.models import PlannerResult


@dataclass(frozen=True)
class SkillDescriptor:
    skill_id: str
    capability_id: str
    name: str
    version: str = "1.0.0"
    dependencies: tuple[str, ...] = ()
    lifecycle: SkillLifecycle = SkillLifecycle.ACTIVE
    marketplace_origin: str = "core"


@dataclass
class SkillResult:
    prompt_hints: dict[str, Any] = field(default_factory=dict)
    output_format_hint: str = "markdown"


@dataclass
class SkillMetrics:
    execution_count: int = 0


@dataclass
class SkillDiagnostics:
    last_error: str = ""


class CopilotSkill(ABC):
    @property
    @abstractmethod
    def descriptor(self) -> SkillDescriptor:
        ...

    @abstractmethod
    def execute(self, context: Any, plan: PlannerResult) -> SkillResult:
        ...
