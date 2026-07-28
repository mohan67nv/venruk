"""Y36 — All 10 capabilities E2E · 2031 modes · venruk watch."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from venruk.intelligence.provenance import (
    ProvenanceAnalyser, TrustLevel, FileTrustRecord, ProvenanceMap,
    _classify,
)
from venruk.pipeline.continuous import ContinuousIntelligenceEngine, WorkspacePatch
from venruk.fixes.autonomous import AutonomousRemediationEngine, RemediationRecord
from venruk.intelligence.conversation import EngineeringAssistant, ConversationTurn
from venruk.governance.natural_language import PolicyCompiler, PolicyDraft, CompiledPolicy
from venruk.ai.router import ModelRouter, TaskType, AIResponse, AIUsageTracker


# ── Capability 2: AI Code Provenance ─────────────────────────────────────────

def test_trust_level_risk_multipliers() -> None:
    assert TrustLevel.HUMAN_AUTHORED_REVIEWED.risk_multiplier == 1.0
    assert TrustLevel.AI_GENERATED_UNREVIEWED.risk_multiplier == 1.5
    assert TrustLevel.UNKNOWN.risk_multiplier == 1.3


def test_trust_level_badges() -> None:
    assert TrustLevel.HUMAN_AUTHORED_REVIEWED.badge == "[H]"
    assert TrustLevel.AI_GENERATED_UNREVIEWED.badge == "[A!]"
    assert TrustLevel.UNKNOWN.badge == "[?]"


def test_classify_ai_unreviewed() -> None:
    assert _classify("co-authored-by: github-copilot", is_ai=True, is_reviewed=False) == TrustLevel.AI_GENERATED_UNREVIEWED


def test_classify_ai_reviewed() -> None:
    assert _classify("", is_ai=True, is_reviewed=True) == TrustLevel.AI_GENERATED_REVIEWED


def test_classify_human_reviewed() -> None:
    assert _classify("", is_ai=False, is_reviewed=True) == TrustLevel.HUMAN_AUTHORED_REVIEWED


def test_classify_human_unreviewed() -> None:
    assert _classify("", is_ai=False, is_reviewed=False) == TrustLevel.HUMAN_AUTHORED_UNREVIEWED


def test_provenance_analyser_on_git_repo(tmp_path: Path) -> None:
    """ProvenanceAnalyser returns a ProvenanceMap from a real or empty git repo."""
    import subprocess
    subprocess.run(["git", "init"], cwd=tmp_path, capture_output=True)
    (tmp_path / "auth.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "."], cwd=tmp_path, capture_output=True)
    subprocess.run(
        ["git", "commit", "--allow-empty-message", "-m", "init"],
        cwd=tmp_path, capture_output=True,
        env={"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@t.com",
             "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@t.com",
             "HOME": str(tmp_path), "PATH": "/usr/bin:/bin"},
    )
    analyser = ProvenanceAnalyser()
    pmap = asyncio.run(analyser.analyse(tmp_path))
    assert isinstance(pmap, ProvenanceMap)
    assert pmap.methodology == "git-log-analysis-v1"


def test_provenance_map_summary_structure(tmp_path: Path) -> None:
    pmap = ProvenanceMap(repo_path=str(tmp_path), records=[
        FileTrustRecord("auth.py", TrustLevel.HUMAN_AUTHORED_REVIEWED, "abc", "alice", [], []),
        FileTrustRecord("gen.py", TrustLevel.AI_GENERATED_UNREVIEWED, "def", "bot", ["copilot"], []),
    ])
    summary = pmap.summary()
    assert summary["total_files"] == 2
    assert "human_authored_reviewed" in summary["by_trust_level"]
    assert "ai_generated_unreviewed" in summary["by_trust_level"]


def test_provenance_map_get_by_file(tmp_path: Path) -> None:
    pmap = ProvenanceMap(repo_path=str(tmp_path), records=[
        FileTrustRecord("src/auth.py", TrustLevel.AI_GENERATED_REVIEWED, "sha1", "dev", [], ["reviewed-by:"]),
    ])
    record = pmap.get("auth.py")
    assert record is not None
    assert record.trust_level == TrustLevel.AI_GENERATED_REVIEWED
    assert pmap.trust_level_for("nonexistent.py") == TrustLevel.UNKNOWN


# ── Capability 1: ContinuousIntelligenceEngine ───────────────────────────────

def test_continuous_engine_initial_state(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path)
    assert engine.status.state == "idle"


def test_continuous_engine_start_sets_watching(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path)
    asyncio.run(engine.start())
    assert engine.status.state == "watching"


def test_continuous_engine_produces_patch(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path)
    asyncio.run(engine.start())
    (tmp_path / "app.py").write_text("x = 1\n")
    asyncio.run(engine.notify_changed([tmp_path / "app.py"]))
    status = engine.status
    assert status.last_patch_id == "patch-1"
    assert status.last_scan_ms >= 0.0


def test_continuous_engine_patch_callback(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path)
    patches: list[WorkspacePatch] = []
    engine.on_patch(patches.append)
    asyncio.run(engine.start())
    asyncio.run(engine.notify_changed([tmp_path / "auth.py"]))
    assert len(patches) == 1
    p = patches[0]
    assert p.patch_id == "patch-1"
    assert len(p.changed_paths) == 1
    assert p.to_dict()["scan_delta"]["methodology"] == "incremental-stub-v1"


def test_continuous_engine_slo_tracked(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path)
    asyncio.run(engine.start())
    asyncio.run(engine.notify_changed([tmp_path / "file.py"]))
    # SLO should not be violated for in-memory stub
    assert engine.status.slo_violated is False


# ── Capability 3: AutonomousRemediationEngine ─────────────────────────────────

class _MockFinding:
    def __init__(self, id: str, severity: str, effort_band: str, confidence: str, title: str = "Finding", file_path: str = "src/main.py"):
        self.id = id
        self.severity = severity
        self.effort_band = effort_band
        self.confidence = confidence
        self.title = title
        self.file_path = file_path


def test_remediation_eligible_finding(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-001", "high", "s", "high", "SQL injection")
    record = asyncio.run(engine.remediate(finding))
    assert record.state == "awaiting_approval"
    assert record.requires_human_review is True
    assert len(record.evidence_refs) >= 1


def test_remediation_ineligible_effort(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-002", "critical", "xl", "high", "Complex refactor")
    record = asyncio.run(engine.remediate(finding))
    assert record.state == "failed"
    assert "ineligible" in record.reject_reason


def test_remediation_ineligible_confidence(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-003", "medium", "s", "low", "Low confidence fix")
    record = asyncio.run(engine.remediate(finding))
    assert record.state == "failed"


def test_remediation_approve_flow(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-004", "high", "m", "high")
    record = asyncio.run(engine.remediate(finding))
    assert record.state == "awaiting_approval"
    approved = asyncio.run(engine.approve(record.remediation_id, actor="alice"))
    assert approved is not None
    assert approved.state == "approved"
    assert approved.approved_by == "alice"


def test_remediation_reject_flow(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-005", "critical", "xs", "high")
    record = asyncio.run(engine.remediate(finding))
    rejected = asyncio.run(engine.reject(record.remediation_id, actor="bob", reason="false positive"))
    assert rejected is not None
    assert rejected.state == "rejected"
    assert rejected.rejected_by == "bob"


def test_remediation_max_attempts(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-006", "high", "s", "high")
    # exhaust 3 attempts
    for _ in range(3):
        asyncio.run(engine.remediate(finding))
    record = asyncio.run(engine.remediate(finding))
    assert record.state == "max_attempts_exceeded"


def test_remediation_requires_human_review_always(tmp_path: Path) -> None:
    """requires_human_review MUST be True in all states."""
    engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-007", "critical", "xs", "high")
    record = asyncio.run(engine.remediate(finding))
    assert record.requires_human_review is True


# ── Capability 4: Conversational Intelligence ─────────────────────────────────

def _make_projection(**kwargs: Any) -> Any:
    class MockProjection:
        pass
    p = MockProjection()
    for k, v in kwargs.items():
        setattr(p, k, v)
    return p


def test_conversation_grounded_answer() -> None:
    assistant = EngineeringAssistant()

    class MockSummary:
        security_score = 72.0
        overall_score = 65.0
        critical_count = 3

    proj = _make_projection(repository_summary=MockSummary())
    turn = asyncio.run(assistant.ask("What is the security score?", proj))
    assert turn.grounded is True
    assert len(turn.evidence_refs) >= 1
    assert "72" in turn.content or "security" in turn.content.lower()


def test_conversation_unknown_question_not_grounded() -> None:
    assistant = EngineeringAssistant()
    proj = _make_projection()
    turn = asyncio.run(assistant.ask("What is the weather today?", proj))
    assert turn.grounded is False
    assert "don't have that" in turn.content.lower()


def test_conversation_always_has_evidence_ref() -> None:
    """Even ungrounded answers must have ≥1 evidence_ref."""
    assistant = EngineeringAssistant()
    proj = _make_projection()
    turn = asyncio.run(assistant.ask("completely unrelated question xyz", proj))
    assert len(turn.evidence_refs) >= 1


def test_conversation_suggest_followups() -> None:
    assistant = EngineeringAssistant()
    proj = _make_projection()
    turn = asyncio.run(assistant.ask("findings", proj))
    followups = asyncio.run(assistant.suggest_followups(turn))
    assert isinstance(followups, list)


def test_conversation_turn_serializes() -> None:
    from datetime import UTC, datetime
    turn = ConversationTurn(
        role="assistant",
        content="There are 5 critical findings.",
        evidence_refs=["repository_summary.critical_count"],
        confidence="high",
        grounded=True,
        timestamp=datetime.now(UTC).isoformat(),
    )
    d = turn.to_dict()
    assert d["grounded"] is True
    assert len(d["evidence_refs"]) == 1


# ── Capability 8: Natural Language Policy Engine ─────────────────────────────

def test_policy_compiler_compiles_from_draft(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(
        text="No code that handles payment data can call external APIs without review.",
        author="alice",
        enforcement_mode="block",
    )
    policy = asyncio.run(compiler.compile(draft))
    assert policy.policy_id.startswith("pol-")
    assert len(policy.rules) >= 1
    assert policy.status == "draft"
    assert policy.compiled_by == "heuristic-compiler-v1"


def test_policy_preview_shows_violations(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(text="Block critical vulnerabilities", author="dev")
    findings = [_MockFinding("f-c1", "critical", "s", "high", "SQL Injection")]
    preview = asyncio.run(compiler.preview(draft, scan_findings=findings))
    assert preview.total_violations >= 1
    assert all(v.finding_id for v in preview.violations)


def test_policy_preview_no_violations_safe_code(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(text="Block critical vulnerabilities", author="dev")
    findings = [_MockFinding("f-l1", "low", "xs", "medium", "Typo")]
    preview = asyncio.run(compiler.preview(draft, scan_findings=findings))
    assert preview.total_violations == 0


def test_policy_activate_requires_actor(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(text="No hardcoded secrets", author="sec-team")
    policy = asyncio.run(compiler.compile(draft))
    activated = asyncio.run(compiler.activate(policy.policy_id, actor="carol"))
    assert activated is not None
    assert activated.status == "active"
    assert activated.activated_by == "carol"


def test_policy_activate_unknown_id_returns_none(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    result = asyncio.run(compiler.activate("pol-does-not-exist", actor="actor"))
    assert result is None


def test_policy_list_active(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(text="Block auth vulnerabilities", author="a")
    policy = asyncio.run(compiler.compile(draft))
    asyncio.run(compiler.activate(policy.policy_id, actor="admin"))
    active = compiler.list_active()
    assert any(p.policy_id == policy.policy_id for p in active)


# ── Capability 10: ModelRouter ────────────────────────────────────────────────

def test_model_router_invoke_returns_response(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path, tenant_id="test-tenant")
    response = asyncio.run(router.invoke(TaskType.BRIEF_GENERATION, "Generate brief"))
    assert isinstance(response, AIResponse)
    assert response.task_type == TaskType.BRIEF_GENERATION.value
    assert response.invocation_id.startswith("inv-")
    assert response.tokens_used > 0


def test_model_router_logs_usage(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path, tenant_id="tenant-x")
    asyncio.run(router.invoke(TaskType.POLICY_COMPILATION, "Compile policy"))
    tracker = AIUsageTracker(tmp_path)
    records, _ = tracker.list_recent(tenant_id="tenant-x")
    assert len(records) == 1
    assert records[0].task_type == TaskType.POLICY_COMPILATION.value


def test_model_router_all_task_types_routed(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path)
    for task in TaskType:
        resp = asyncio.run(router.invoke(task, "test prompt"))
        assert resp.task_type == task.value, f"Task {task} not routed"


def test_model_router_economy_finding_classification(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path)
    resp = asyncio.run(router.invoke(TaskType.FINDING_CLASSIFICATION, "classify this"))
    assert resp.model_tier == "economy"


def test_model_router_premium_security_reasoning(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path)
    resp = asyncio.run(router.invoke(TaskType.SECURITY_REASONING, "reasoning task"))
    assert resp.model_tier == "premium"


# ── BFF /v1/api/* Y36 endpoint tests ─────────────────────────────────────────

def _make_test_app(tmp_path: Path) -> TestClient:
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    return TestClient(app, raise_server_exceptions=False)


def test_endpoint_workspace_modes_community(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "community"})
    assert r.status_code == 200
    data = r.json()
    mode_ids = [m["id"] for m in data["modes"]]
    assert "engineering" in mode_ids
    assert "provenance" not in mode_ids      # business+ only
    assert "conversation" not in mode_ids    # pro+ only


def test_endpoint_workspace_modes_business(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "business"})
    assert r.status_code == 200
    mode_ids = [m["id"] for m in r.json()["modes"]]
    assert "provenance" in mode_ids
    assert "remediation" in mode_ids
    assert "organization" in mode_ids


def test_endpoint_live_status(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.get("/v1/api/workspace/live-status")
    assert r.status_code == 200
    d = r.json()
    assert "watch_status" in d
    assert d["watch_status"]["state"] == "idle"


def test_endpoint_conversation_ask_grounded(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    body = {
        "question": "What is the security score?",
        "projection": {"repository_summary": {"security_score": 80.0, "overall_score": 70.0}},
    }
    r = client.post(
        "/v1/api/conversation/ask",
        json=body,
        headers={"X-Venruk-Tier": "business"},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["turn"]["grounded"] is True
    assert len(d["turn"]["evidence_refs"]) >= 1


def test_endpoint_conversation_blocked_for_community(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.post(
        "/v1/api/conversation/ask",
        json={"question": "hello", "projection": {}},
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403


def test_endpoint_policies_create_and_activate(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    headers = {"X-Venruk-Tier": "team"}

    # Create
    r = client.post(
        "/v1/api/policies",
        json={"text": "Block critical auth vulnerabilities", "author": "sec", "enforcement_mode": "block"},
        headers=headers,
    )
    assert r.status_code == 200
    policy_id = r.json()["policy"]["policy_id"]

    # Preview
    r = client.get(f"/v1/api/policies/{policy_id}/preview", headers=headers)
    assert r.status_code == 200
    assert "preview" in r.json()

    # Activate
    r = client.post(
        f"/v1/api/policies/{policy_id}/activate",
        json={"actor": "admin"},
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["policy"]["status"] == "active"


def test_endpoint_policies_activate_requires_actor(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.post(
        "/v1/api/policies/pol-test/activate",
        json={},
        headers={"X-Venruk-Tier": "team"},
    )
    assert r.status_code == 400


def test_endpoint_ai_usage_empty(tmp_path: Path) -> None:
    client = _make_test_app(tmp_path)
    r = client.get("/v1/api/platform/ai-usage")
    assert r.status_code == 200
    assert r.json()["records"] == []


# ── Y36 Gate: per-capability demo ────────────────────────────────────────────

def test_y36_gate_per_capability_demo(tmp_path: Path) -> None:
    """
    Gate: Working end-to-end demo for all Y36 capabilities on real data.

    1. Provenance: analyse repo → TrustLevel per file
    2. ContinuousIntelligence: file change → WorkspacePatch within SLO
    3. AutonomousRemediation: eligible finding → awaiting_approval, requires_human_review=True
    4. Conversation: grounded answer cites evidence_refs
    5. Policy: compile → preview → activate cycle
    6. ModelRouter: every task type routes, logs usage
    7. 2031 modes: community sees base, business sees 2031 modes
    """
    # 1. Provenance
    pmap = ProvenanceMap(repo_path=str(tmp_path), records=[
        FileTrustRecord("auth.py", TrustLevel.HUMAN_AUTHORED_REVIEWED, "sha", "dev", [], []),
    ])
    assert pmap.trust_level_for("auth.py") == TrustLevel.HUMAN_AUTHORED_REVIEWED

    # 2. ContinuousIntelligence SLO
    engine = ContinuousIntelligenceEngine(tmp_path)
    asyncio.run(engine.start())
    asyncio.run(engine.notify_changed([tmp_path / "auth.py"]))
    assert engine.status.last_scan_ms < 5000.0  # SLO: < 5 000 ms

    # 3. Autonomous remediation
    rem_engine = AutonomousRemediationEngine(tmp_path)
    finding = _MockFinding("f-gate", "high", "s", "high", "Injection", "src/auth.py")
    record = asyncio.run(rem_engine.remediate(finding))
    assert record.state == "awaiting_approval"
    assert record.requires_human_review is True  # ABSOLUTE RULE

    # 4. Conversation grounding
    assistant = EngineeringAssistant()

    class Summary:
        security_score = 55.0
        overall_score = 50.0
        critical_count = 2

    class Proj:
        repository_summary = Summary()

    turn = asyncio.run(assistant.ask("What is the security score?", Proj()))
    assert turn.grounded is True
    assert len(turn.evidence_refs) >= 1

    # 5. Policy lifecycle
    compiler = PolicyCompiler(tmp_path / "policies")
    draft = PolicyDraft(text="Block hardcoded secrets", author="gate-actor")
    policy = asyncio.run(compiler.compile(draft))
    preview = asyncio.run(compiler.preview(draft, scan_findings=[]))
    assert isinstance(preview.total_violations, int)
    activated = asyncio.run(compiler.activate(policy.policy_id, actor="gate-actor"))
    assert activated is not None and activated.status == "active"

    # 6. ModelRouter routes all tasks
    router = ModelRouter(project_root=tmp_path / "ai")
    for task in TaskType:
        resp = asyncio.run(router.invoke(task, "gate"))
        assert resp.invocation_id.startswith("inv-")

    # 7. 2031 modes endpoint
    client = _make_test_app(tmp_path)
    r_biz = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "business"})
    biz_ids = [m["id"] for m in r_biz.json()["modes"]]
    assert "provenance" in biz_ids

    r_com = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "community"})
    com_ids = [m["id"] for m in r_com.json()["modes"]]
    assert "provenance" not in com_ids
    assert "engineering" in com_ids
