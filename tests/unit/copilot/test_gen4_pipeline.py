"""Update test execution store for frozen CopilotExecution."""
from __future__ import annotations

import pytest

from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.compose.composer import ResponseComposer
from venruk.copilot.config import CopilotConfig
from venruk.copilot.conversation.policy import ConversationPolicy, PolicyVerdict
from venruk.copilot.conversation.manager import ConversationManager
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.execution.store import ExecutionStore
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import NO_EVIDENCE_MESSAGE
from venruk.copilot.planner.planner import CopilotPlanner
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.mock import MockProvider
from venruk.copilot.providers.registry import ProviderRegistry
from venruk.copilot.providers.router import ModelRouter
from venruk.copilot.skills.registry import SkillRegistry


class _FakePlatformResult:
    scan_id = "abc123"
    finding_count = 5
    capability_count = 3
    entity_count = 10
    repository_health = "good"


@pytest.fixture
def kernel():
    reg = ProviderRegistry()
    reg.register(MockProvider())
    return CopilotKernel(
        CopilotConfig(model_provider="mock"),
        router=ModelRouter(reg),
    )


def test_planner_selects_capability():
    plan = CopilotPlanner().plan("What are the security risks?")
    assert plan.intent == "risk"
    assert plan.capability_id == "risk_explanation"
    assert plan.skill_ids


def test_capability_registry_discover():
    caps = CapabilityRegistry.with_defaults().discover()
    ids = {c.capability_id for c in caps}
    assert "risk_explanation" in ids
    assert "engineering_search" in ids
    assert "trend_analysis" in ids


def test_skill_registry_resolve():
    skills = SkillRegistry.with_defaults().resolve_for_capability("architecture_review")
    assert skills


def test_context_builder_from_gen1():
    plan = CopilotPlanner().plan("find dependencies")
    ctx = ContextBuilder().build("find dependencies", plan, _FakePlatformResult())
    assert ctx.repository is not None
    assert ctx.platform_summary["finding_count"] == 5


def test_prompt_assembler_deterministic():
    plan = CopilotPlanner().plan("risk question")
    ctx = ContextBuilder().build("risk question", plan, _FakePlatformResult())
    p1 = PromptAssembler().assemble(ctx, plan)
    p2 = PromptAssembler().assemble(ctx, plan)
    assert "Venruk Engineering Copilot" in p1
    assert p1 == p2


def test_response_composer_no_evidence_override():
    from venruk.copilot.providers.base import ModelResponse

    raw = ModelResponse(text="Hallucinated answer", model_name="mock")
    resp = ResponseComposer().compose("q", "general", raw, None)
    assert resp.content == NO_EVIDENCE_MESSAGE
    assert not resp.has_evidence


def test_kernel_full_pipeline_with_evidence(kernel):
    resp = kernel.ask("What are the risks?", _FakePlatformResult())
    assert resp.has_evidence
    assert resp.citation_labels
    assert "abc123" in resp.answer or resp.citation_labels


def test_conversation_policy_blocks_sensitive():
    mgr = ConversationManager()
    session = mgr.start_session(project_root="/secret-classified-repo")
    policy = ConversationPolicy()
    assert policy.pre_check(session, "hello") == PolicyVerdict.BLOCK


def test_execution_store_append(tmp_path):
    from datetime import UTC, datetime

    from venruk.copilot.compose.models import CopilotResponse
    from venruk.copilot.execution.metrics import TokenUsage
    from venruk.copilot.execution.record import (
        ContextSnapshot,
        CopilotExecution,
        ExecutionDiagnostics,
        ExecutionMetrics,
        ExecutionTimeline,
        UserRequest,
    )
    from venruk.platform import PlatformConfidence, PlatformProvenance

    store = ExecutionStore(tmp_path / "exec.jsonl")
    plan = CopilotPlanner().plan("test")
    now = datetime.now(UTC)
    usage = TokenUsage()
    execution = CopilotExecution(
        execution_id="e1",
        tenant_id="default",
        organization_id="default",
        session_id="s1",
        request=UserRequest(query="test"),
        planner_result=plan,
        capability_id=plan.capability_id,
        skill_ids=plan.skill_ids,
        context_snapshot=ContextSnapshot.from_summary({}),
        prompt_hash="x",
        provider="mock",
        model="mock",
        raw_model_output="ok",
        response=CopilotResponse(
            response_id="r1",
            format=__import__("venruk.copilot.models", fromlist=["OutputFormat"]).OutputFormat.MARKDOWN,
            content="ok",
            citations=(),
            has_evidence=True,
            confidence=PlatformConfidence(score=1.0),
            provenance=PlatformProvenance(engine_name="gen4-copilot", engine_version="2.0.0"),
        ),
        citations=(),
        evidence=(),
        latency_ms=0,
        token_usage=usage,
        cost_usd=None,
        confidence=PlatformConfidence(score=1.0),
        timeline=ExecutionTimeline(started_at=now, completed_at=now),
        metrics=ExecutionMetrics(token_usage=usage),
        diagnostics=ExecutionDiagnostics(),
        created_at=now,
    )
    store.append(execution)
    assert len(store.tail()) == 1
    assert store.get("e1") is not None
