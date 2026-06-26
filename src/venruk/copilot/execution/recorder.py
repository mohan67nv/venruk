"""Record and audit copilot executions."""
from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.config import CopilotConfig
from venruk.copilot.context.models import CopilotContext
from venruk.copilot.execution.record import (
    CopilotExecution,
    ExecutionDiagnostics,
    ExecutionMetrics,
    ExecutionTimeline,
)
from venruk.copilot.execution.store import ExecutionStore
from venruk.copilot.planner.models import PlannerResult
from venruk.trust.ai_decision import AIDecisionRecord, record_ai_decision


class ExecutionRecorder:
    def __init__(self, store: ExecutionStore | None = None) -> None:
        self._store = store or ExecutionStore()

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
    ) -> CopilotExecution:
        completed = datetime.now(UTC)
        prompt_hash = hashlib.sha256(context.query.encode()).hexdigest()[:16]
        execution = CopilotExecution(
            execution_id=str(uuid.uuid4()),
            tenant_id=config.tenant_id,
            organization_id=config.organization_id,
            session_id=session_id,
            request_query=query,
            planner_result=plan,
            response=response,
            timeline=ExecutionTimeline(started_at=started_at, completed_at=completed),
            metrics=ExecutionMetrics(token_usage=token_usage),
            diagnostics=ExecutionDiagnostics(provider=provider_id, model=model_name),
            confidence=response.confidence,
            context_snapshot=dict(context.platform_summary),
            prompt_hash=prompt_hash,
        )
        self._store.append(execution)
        record_ai_decision(
            AIDecisionRecord(
                actor=session_id,
                model_provider=provider_id,
                query=query,
                has_evidence=response.has_evidence,
                citation_count=len(response.citations),
                metadata={"execution_id": execution.execution_id},
            )
        )
        return execution
