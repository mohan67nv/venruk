"""Record and audit copilot executions."""
from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.config import CopilotConfig
from venruk.copilot.context.models import CopilotContext
from venruk.copilot.evidence.citation import Citation, EvidenceRef
from venruk.copilot.execution.metrics import ExecutionMetrics, TokenUsage
from venruk.copilot.execution.record import (
    ContextSnapshot,
    CopilotExecution,
    ExecutionDiagnostics,
    ExecutionTimeline,
    UserRequest,
)
from venruk.copilot.execution.store import ExecutionStore
from venruk.copilot.planner.models import PlannerResult
from venruk.trust.ai_decision import record_ai_decision
from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink


class ExecutionRecorder:
    def __init__(self, store: ExecutionStore | None = None, audit_path=None) -> None:
        self._store = store or ExecutionStore()
        from pathlib import Path

        path = audit_path or Path(".venruk/store/copilot_audit.jsonl")
        self._emitter = AuditEmitter(FilesystemAuditSink(path))

    def record(
        self,
        *,
        session_id: str,
        query: str,
        plan: PlannerResult,
        context: CopilotContext,
        response: CopilotResponse,
        config: CopilotConfig,
        started_at: datetime,
        provider_id: str,
        model_name: str,
        token_usage: int = 0,
        cost_usd: float | None = None,
        citation_objects: tuple[Citation, ...] = (),
    ) -> CopilotExecution:
        completed = datetime.now(UTC)
        prompt_hash = hashlib.sha256(context.query.encode()).hexdigest()[:16]
        slots = tuple(r.slot for r in plan.context_requirements)
        ctx_snap = ContextSnapshot.from_summary(context.platform_summary, slots=slots)
        evidence = tuple(
            EvidenceRef(ref_id=c.ref_id, source=c.source, scan_id=c.scan_id, label=c.label)
            for c in citation_objects
        )
        usage = TokenUsage(prompt_tokens=max(0, token_usage // 2), completion_tokens=max(0, token_usage // 2))
        execution = CopilotExecution(
            execution_id=str(uuid.uuid4()),
            tenant_id=config.tenant_id,
            organization_id=config.organization_id,
            session_id=session_id,
            request=UserRequest(query=query, session_id=session_id),
            planner_result=plan,
            capability_id=plan.capability_id,
            skill_ids=plan.skill_ids,
            context_snapshot=ctx_snap,
            prompt_hash=prompt_hash,
            provider=provider_id,
            model=model_name,
            raw_model_output=response.raw_model_output or str(response.content),
            response=response,
            citations=citation_objects,
            evidence=evidence,
            latency_ms=int((completed - started_at).total_seconds() * 1000),
            token_usage=usage,
            cost_usd=cost_usd,
            confidence=response.confidence,
            timeline=ExecutionTimeline(started_at=started_at, completed_at=completed),
            metrics=ExecutionMetrics(token_usage=usage, cost_usd=cost_usd),
            diagnostics=ExecutionDiagnostics(provider=provider_id, model=model_name),
            created_at=completed,
        )
        self._store.append(execution)
        record_ai_decision(execution.to_ai_decision_record())
        self._emitter.emit(
            AuditEvent(
                event_type="copilot.execution",
                actor=session_id,
                resource_type="copilot_execution",
                resource_id=execution.execution_id,
                tenant_id=config.tenant_id,
                metadata={"capability_id": plan.capability_id, "has_evidence": response.has_evidence},
            )
        )
        return execution
