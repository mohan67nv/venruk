"""CopilotExecution frozen models (GA-10 Part 9)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.evidence.citation import Citation, EvidenceRef
from venruk.copilot.execution.metrics import ExecutionMetrics, TokenUsage
from venruk.copilot.planner.models import PlannerResult
from venruk.platform import PlatformConfidence
from venruk.trust.ai_decision import AIDecisionRecord


@dataclass(frozen=True)
class UserRequest:
    query: str
    session_id: str = ""
    output_format: str = "markdown"


@dataclass(frozen=True)
class ContextSnapshot:
    """Serialized context slots used — not full Gen1–3 payloads."""

    slots: tuple[str, ...]
    platform_summary: dict[str, Any]
    evidence_ref_count: int = 0

    @classmethod
    def from_summary(cls, summary: dict[str, Any], slots: tuple[str, ...] = ()) -> "ContextSnapshot":
        return cls(
            slots=slots or tuple(summary.keys()),
            platform_summary=dict(summary),
            evidence_ref_count=len(summary.get("evidence_refs", [])),
        )


@dataclass(frozen=True)
class ExecutionTimeline:
    started_at: datetime
    completed_at: datetime

    @property
    def latency_ms(self) -> int:
        return int((self.completed_at - self.started_at).total_seconds() * 1000)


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
    request: UserRequest
    planner_result: PlannerResult
    capability_id: str
    skill_ids: tuple[str, ...]
    context_snapshot: ContextSnapshot
    prompt_hash: str
    provider: str
    model: str
    raw_model_output: str
    response: CopilotResponse
    citations: tuple[Citation, ...]
    evidence: tuple[EvidenceRef, ...]
    latency_ms: int
    token_usage: TokenUsage
    cost_usd: float | None
    confidence: PlatformConfidence
    timeline: ExecutionTimeline
    metrics: ExecutionMetrics
    diagnostics: ExecutionDiagnostics
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def request_query(self) -> str:
        return self.request.query

    def summary(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "has_evidence": self.response.has_evidence,
            "latency_ms": self.latency_ms,
            "capability_id": self.capability_id,
            "skill_ids": list(self.skill_ids),
        }

    def to_ai_decision_record(self) -> AIDecisionRecord:
        return AIDecisionRecord(
            actor=self.session_id,
            model_provider=self.provider,
            query=self.request.query,
            has_evidence=self.response.has_evidence,
            citation_count=len(self.citations),
            metadata={
                "execution_id": self.execution_id,
                "capability_id": self.capability_id,
                "model": self.model,
                "latency_ms": self.latency_ms,
            },
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "tenant_id": self.tenant_id,
            "organization_id": self.organization_id,
            "session_id": self.session_id,
            "request": {"query": self.request.query},
            "capability_id": self.capability_id,
            "skill_ids": list(self.skill_ids),
            "provider": self.provider,
            "model": self.model,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat(),
            "summary": self.summary(),
        }
