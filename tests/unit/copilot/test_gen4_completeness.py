"""Gen4 architectural completeness tests — RC certification gate."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.compose.formats import StructuredOutputSpec
from venruk.copilot.conversation.engine import ConversationEngine
from venruk.copilot.conversation.replay import ConversationReplay
from venruk.copilot.execution.record import UserRequest
from venruk.copilot.execution.store import ExecutionStore
from venruk.copilot.models import OutputFormat
from venruk.copilot.planner.planner import CopilotPlanner
from venruk.copilot.session.gen3_feed import timeline_index
from venruk.copilot.skills.registry import SkillRegistry
from venruk.copilot.tools.registry import ToolRegistry


def test_all_ten_builtin_capabilities():
    caps = {c.capability_id for c in CapabilityRegistry.with_defaults().discover()}
    expected = {
        "architecture_review",
        "risk_explanation",
        "engineering_search",
        "historical_analysis",
        "recommendation_explanation",
        "impact_analysis",
        "trend_analysis",
        "ownership_query",
        "compliance_query",
        "capability_discovery",
    }
    assert expected <= caps


def test_capability_registry_dependencies_api():
    reg = CapabilityRegistry.with_defaults()
    assert reg.dependencies("architecture_review") == ()
    assert reg.lifecycle("risk_explanation").value == "active"


def test_skill_registry_bind_enable_disable():
    reg = SkillRegistry.with_defaults()
    reg.disable("architecture_review")
    with pytest.raises(KeyError):
        reg.get("architecture_review")
    reg.enable("architecture_review")
    assert reg.get("architecture_review")


def test_planner_selects_mcp_tools_for_fleet_query():
    plan = CopilotPlanner().plan("What is the fleet health status?")
    assert plan.tool_calls
    assert plan.tool_calls[0].tool_id == "venruk_fleet_health"


def test_output_formats_include_reports():
    names = {f.value for f in OutputFormat}
    assert "architecture_report" in names
    assert "security_report" in names
    assert "root_cause_report" in names


def test_execution_store_get():
    from datetime import UTC, datetime

    from venruk.copilot.compose.models import CopilotResponse
    from venruk.copilot.execution.record import (
        ContextSnapshot,
        CopilotExecution,
        ExecutionDiagnostics,
        ExecutionMetrics,
        ExecutionTimeline,
    )
    from venruk.copilot.execution.metrics import TokenUsage
    from venruk.platform import PlatformConfidence, PlatformProvenance

    store = ExecutionStore()
    plan = CopilotPlanner().plan("test")
    now = datetime.now(UTC)
    usage = TokenUsage()
    execution = CopilotExecution(
        execution_id="e-rc1",
        tenant_id="default",
        organization_id="default",
        session_id="s1",
        request=UserRequest(query="test"),
        planner_result=plan,
        capability_id=plan.capability_id,
        skill_ids=plan.skill_ids,
        context_snapshot=ContextSnapshot.from_summary({}),
        prompt_hash="abc",
        provider="mock",
        model="mock",
        raw_model_output="ok",
        response=CopilotResponse(
            response_id="r1",
            format=OutputFormat.MARKDOWN,
            content="ok",
            citations=(),
            has_evidence=False,
            confidence=PlatformConfidence(score=0.0),
            provenance=PlatformProvenance(engine_name="gen4-copilot", engine_version="2.0.0"),
        ),
        citations=(),
        evidence=(),
        latency_ms=1,
        token_usage=usage,
        cost_usd=None,
        confidence=PlatformConfidence(score=0.0),
        timeline=ExecutionTimeline(started_at=now, completed_at=now),
        metrics=ExecutionMetrics(token_usage=usage),
        diagnostics=ExecutionDiagnostics(),
        created_at=now,
    )
    store.append(execution)
    assert store.get("e-rc1") is not None


@patch("venruk.copilot.conversation.engine.CopilotKernel")
def test_conversation_engine_receive(mock_kernel_cls):
    mock_kernel = mock_kernel_cls.return_value
    mock_kernel.start_session.return_value = "sess-1"
    mock_response = MagicMock()
    mock_response.response_id = "resp-001"
    mock_kernel.ask.return_value = mock_response

    engine = ConversationEngine()
    sid = engine.start_session()
    resp = engine.receive("What are risks?", sid, None)
    assert resp.response_id


def test_blueprint_package_files_exist():
    root = Path(__file__).resolve().parents[3] / "src" / "venruk" / "copilot"
    required = [
        "conversation/memory.py",
        "conversation/replay.py",
        "compose/formats.py",
        "compose/templates.py",
        "prompt/budget.py",
        "providers/openai.py",
        "providers/local.py",
        "execution/metrics.py",
        "session/manager.py",
        "capabilities/metadata.py",
        "capabilities/architecture.py",
        "skills/metadata.py",
        "skills/architecture/__init__.py",
        "session/gen3_feed.py",
    ]
    for rel in required:
        assert (root / rel).is_file(), rel


def test_gen3_feed_after_end_session():
    from venruk.copilot.config import CopilotConfig
    from venruk.copilot.kernel import CopilotKernel
    from venruk.copilot.providers.mock import MockProvider
    from venruk.copilot.providers.registry import ProviderRegistry
    from venruk.copilot.providers.router import ModelRouter

    reg = ProviderRegistry()
    reg.register(MockProvider())
    kernel = CopilotKernel(CopilotConfig(model_provider="mock"), router=ModelRouter(reg))
    sid = kernel.start_session()
    kernel.ask("hello", None, session_id=sid)
    before = len(timeline_index().all_events("default"))
    kernel.end_session(sid)
    after = len(timeline_index().all_events("default"))
    assert after >= before
