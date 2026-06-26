"""CopilotExecution models (GA-10 v2.0)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.planner.models import PlannerResult
from venruk.platform import PlatformConfidence


@dataclass(frozen=True)
class ExecutionTimeline:
    started_at: datetime
    completed_at: datetime

    @property
    def latency_ms(self) -> int:
        return int((self.completed_at - self.started_at).total_seconds() * 1000)


@dataclass
class ExecutionMetrics:
    token_usage: int = 0
    cost_usd: float | None = None


@dataclass
class ExecutionDiagnostics:
    provider: str = ""
    model: str = ""
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class CopilotExecution:
    execution_id: str
    tenant_id: str
    organization_id: str
    session_id: str
    request_query: str
    planner_result: PlannerResult
    response: CopilotResponse
    timeline: ExecutionTimeline
    metrics: ExecutionMetrics
    diagnostics: ExecutionDiagnostics
    confidence: PlatformConfidence
    context_snapshot: dict[str, Any] = field(default_factory=dict)
    prompt_hash: str = ""

    def summary(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "has_evidence": self.response.has_evidence,
            "latency_ms": self.timeline.latency_ms,
            "capability_id": self.planner_result.capability_id,
        }
