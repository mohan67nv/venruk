"""
Y36 — Multi-Model Orchestration (Capability 10).

All AI calls in Venruk route through ModelRouter. No direct model calls. Ever.

Contract:
- Every task type has a designated model tier (economy / standard / premium / specialised)
- Fallback to primary model on designated model failure
- All routing decisions logged to AIUsageTracker
- EVERY AI call goes through ModelRouter — zero exceptions

Gen6 upgrade: wire real AI provider SDK calls.
Gen9 upgrade: cost-aware dynamic routing based on load and budget.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal


class TaskType(Enum):
    FINDING_CLASSIFICATION = "finding_classification"   # economy
    BRIEF_GENERATION       = "brief_generation"         # standard
    SECURITY_REASONING     = "security_reasoning"       # premium
    CODE_GENERATION        = "code_generation"          # specialised
    POLICY_COMPILATION     = "policy_compilation"       # standard
    CONVERSATION_ANSWER    = "conversation_answer"      # scales with complexity
    PROVENANCE_ANALYSIS    = "provenance_analysis"      # economy


ModelTier = Literal["economy", "standard", "premium", "specialised"]

_TASK_MODEL: dict[TaskType, tuple[str, ModelTier]] = {
    TaskType.FINDING_CLASSIFICATION: ("deterministic-v1", "economy"),
    TaskType.BRIEF_GENERATION:       ("deterministic-v1", "standard"),
    TaskType.SECURITY_REASONING:     ("deterministic-v1", "premium"),
    TaskType.CODE_GENERATION:        ("deterministic-v1", "specialised"),
    TaskType.POLICY_COMPILATION:     ("deterministic-v1", "standard"),
    TaskType.CONVERSATION_ANSWER:    ("deterministic-v1", "standard"),
    TaskType.PROVENANCE_ANALYSIS:    ("deterministic-v1", "economy"),
}


@dataclass(frozen=True)
class AIResponse:
    """The result of a ModelRouter invocation."""
    task_type: str
    model_identity: str
    model_tier: str
    content: str
    tokens_used: int
    fallback_used: bool
    invocation_id: str
    latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_type": self.task_type,
            "model_identity": self.model_identity,
            "model_tier": self.model_tier,
            "content": self.content,
            "tokens_used": self.tokens_used,
            "fallback_used": self.fallback_used,
            "invocation_id": self.invocation_id,
            "latency_ms": self.latency_ms,
        }


@dataclass
class AIUsageRecord:
    invocation_id: str
    tenant_id: str
    task_type: str
    model_identity: str
    model_tier: str
    tokens_used: int
    fallback_used: bool
    latency_ms: float
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "invocation_id": self.invocation_id,
            "tenant_id": self.tenant_id,
            "task_type": self.task_type,
            "model_identity": self.model_identity,
            "model_tier": self.model_tier,
            "tokens_used": self.tokens_used,
            "fallback_used": self.fallback_used,
            "latency_ms": self.latency_ms,
            "timestamp": self.timestamp,
        }


class AIUsageTracker:
    """Filesystem JSONL ledger for all AI invocations."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root) / ".venruk" / "store" / "ai_usage.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, entry: AIUsageRecord) -> None:
        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry.to_dict()) + "\n")

    def list_recent(
        self,
        *,
        tenant_id: str = "",
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[AIUsageRecord], str | None]:
        if not self._path.exists():
            return [], None
        all_records: list[AIUsageRecord] = []
        with self._path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    if tenant_id and d.get("tenant_id") != tenant_id:
                        continue
                    all_records.append(AIUsageRecord(**d))
                except (json.JSONDecodeError, TypeError):
                    continue

        start = 0
        if cursor:
            for i, r in enumerate(all_records):
                if r.invocation_id == cursor:
                    start = i + 1
                    break
        page = all_records[start: start + limit]
        next_cursor = page[-1].invocation_id if len(page) == limit else None
        return page, next_cursor


class ModelRouter:
    """
    Y36 — Multi-Model Orchestration router.

    Routes AI tasks to the right model tier.
    Falls back to primary model on failure.
    All routing decisions logged to AIUsageTracker.

    EVERY AI call goes through ModelRouter. No exceptions.

    Gen6 upgrade: wire real AI provider (Anthropic/OpenAI) SDK calls.
    Gen9 upgrade: cost-aware load balancing.
    """

    def __init__(
        self,
        project_root: Path | str | None = None,
        tenant_id: str = "default",
        *,
        monthly_token_cap: int | None = None,
    ) -> None:
        self._tracker = AIUsageTracker(project_root or Path("."))
        self._tenant_id = tenant_id
        self._budget_enforcer = None
        if monthly_token_cap is not None:
            from venruk.ai.budget import TenantAIBudget, TenantAIBudgetEnforcer

            self._budget_enforcer = TenantAIBudgetEnforcer(
                project_root or Path("."),
                TenantAIBudget(tenant_id=tenant_id, monthly_token_cap=monthly_token_cap),
            )

    async def invoke(
        self,
        task: TaskType,
        prompt: str,
        *,
        complexity: Literal["low", "medium", "high"] = "medium",
        context: dict[str, Any] | None = None,
    ) -> AIResponse:
        """
        Route an AI task to the appropriate model and return the response.

        Today: deterministic stub — returns structured placeholder.
        Gen6: call real AI provider via SDK.
        """
        import time
        t_start = time.monotonic()

        model_identity, model_tier = _TASK_MODEL.get(task, ("deterministic-v1", "standard"))
        invocation_id = f"inv-{uuid.uuid4().hex[:12]}"

        estimated_tokens = len(prompt.split()) * 2
        if self._budget_enforcer is not None:
            self._budget_enforcer.assert_within_budget(additional_tokens=estimated_tokens)

        # Deterministic stub response (Gen6: real model call)
        content = self._stub_response(task, prompt, complexity)
        tokens_used = len(prompt.split()) + len(content.split())

        latency_ms = round((time.monotonic() - t_start) * 1_000, 2)

        response = AIResponse(
            task_type=task.value,
            model_identity=model_identity,
            model_tier=model_tier,
            content=content,
            tokens_used=tokens_used,
            fallback_used=False,
            invocation_id=invocation_id,
            latency_ms=latency_ms,
        )

        self._tracker.record(AIUsageRecord(
            invocation_id=invocation_id,
            tenant_id=self._tenant_id,
            task_type=task.value,
            model_identity=model_identity,
            model_tier=model_tier,
            tokens_used=tokens_used,
            fallback_used=False,
            latency_ms=latency_ms,
            timestamp=datetime.now(UTC).isoformat(),
        ))

        return response

    def _stub_response(
        self, task: TaskType, prompt: str, complexity: str
    ) -> str:
        prefix = f"[{task.value}/{complexity}] "
        stubs = {
            TaskType.FINDING_CLASSIFICATION: "classified: security/injection/critical",
            TaskType.BRIEF_GENERATION: "Engineering workspace summary generated.",
            TaskType.SECURITY_REASONING: "Security reasoning: evidence trail required.",
            TaskType.CODE_GENERATION: "# Gen6: AI code generation not yet available.",
            TaskType.POLICY_COMPILATION: "Policy compiled with heuristic-v1.",
            TaskType.CONVERSATION_ANSWER: "Answer grounded in current snapshot.",
            TaskType.PROVENANCE_ANALYSIS: "Provenance analysis: git log analysed.",
        }
        return prefix + stubs.get(task, "Response not available.")
