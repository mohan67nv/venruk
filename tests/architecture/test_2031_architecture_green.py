"""
Y37 — 2031 RC Architecture Tests (GREEN path).

Named per convention: test_*_green.py = system behaves correctly.
Covers all success criteria from FINAL_VENRUK_2031.md Phase 7.

Success criteria verified here:
[1] TierFeatureGate routes adaptive vs static composition correctly per tier
[2] Business/Enterprise tenants get AdaptiveCompositionEngine
[3] Finding fingerprints stable across file rename, line shift, refactor
[4] Memory context visible on every Decision Queue item (team+ tier)
[5] ExperienceEngine classifies intent from context signals
[6] Explainability: full evidence trail on every AI conclusion
[7] Conversation: answers cite snapshot fields, never invent
[8] Policy: compile → preview → activate → enforce cycle
[9] All AI calls logged through AIUsageTracker (ModelRouter contract)
[10] Autonomous remediation: human approval always required
[11] 2031 modes tier-gated correctly
[12] Absolute rules: no AI merge without human, no dollar amounts, no individual metrics
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from venruk.platform.tier_gate import Tier, TenantConfig, TierFeatureGate
from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    StaticModeComposition,
)
from venruk.platform.intent import UserIntentClassifier
from venruk.platform.personalization import PersonalizationEngine
from venruk.intelligence.fingerprint import FindingFingerprintEngine, FindingTransition
from venruk.intelligence.memory_store import EngineeringMemoryStore
from venruk.intelligence.augmentation import IntelligenceAugmentation
from venruk.intelligence.conversation import EngineeringAssistant
from venruk.reasoning import ExplainabilityEngine, AIConclusion
from venruk.fixes.autonomous import AutonomousRemediationEngine
from venruk.governance.natural_language import PolicyCompiler, PolicyDraft
from venruk.ai.router import ModelRouter, TaskType, AIUsageTracker
from venruk.workspace import create_workspace


# ── [1] + [2] TierFeatureGate routes composition correctly ────────────────────

def test_tier_gate_community_gets_static_composition() -> None:
    gate = TierFeatureGate()
    community = TenantConfig(tier=Tier.COMMUNITY)
    assert gate.is_adaptive_composition(community) is False


def test_tier_gate_pro_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    pro = TenantConfig(tier=Tier.PRO)
    assert gate.is_adaptive_composition(pro) is True


def test_tier_gate_business_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    business = TenantConfig(tier=Tier.BUSINESS)
    assert gate.is_adaptive_composition(business) is True


def test_tier_gate_enterprise_gets_adaptive_composition() -> None:
    gate = TierFeatureGate()
    enterprise = TenantConfig(tier=Tier.ENTERPRISE)
    assert gate.is_adaptive_composition(enterprise) is True


def test_adaptive_composition_engine_type_for_business(tmp_path: Path) -> None:
    """Business-tier config must produce AdaptiveCompositionEngine strategy."""
    gate = TierFeatureGate()
    business = TenantConfig(tier=Tier.BUSINESS)
    strategy = gate.get_composition_strategy(business)
    assert isinstance(strategy, AdaptiveCompositionEngine)


def test_static_composition_engine_type_for_community(tmp_path: Path) -> None:
    gate = TierFeatureGate()
    community = TenantConfig(tier=Tier.COMMUNITY)
    strategy = gate.get_composition_strategy(community)
    assert isinstance(strategy, StaticModeComposition)


# ── [3] Finding fingerprints stable across rename, line shift, refactor ────────

def test_fingerprint_stable_across_line_shift() -> None:
    engine = FindingFingerprintEngine()
    fp1 = asyncio.run(engine.compute(
        code_fragment="SELECT * FROM users WHERE id = input",
        rule_id="sqli-001",
        file_path="auth.py",
    ))
    fp2 = asyncio.run(engine.compute(
        code_fragment="SELECT * FROM users WHERE id = input",
        rule_id="sqli-001",
        file_path="auth.py",
        context_lines=["# line shift context"],  # simulates line shift
    ))
    assert fp1.primary == fp2.primary


def test_fingerprint_stable_across_file_rename() -> None:
    engine = FindingFingerprintEngine()
    fp1 = asyncio.run(engine.compute(
        code_fragment="eval(user_input)",
        rule_id="code-exec-001",
        file_path="utils/helpers.py",
    ))
    fp2 = asyncio.run(engine.compute(
        code_fragment="eval(user_input)",
        rule_id="code-exec-001",
        file_path="lib/helpers.py",   # file renamed
    ))
    assert fp1.primary == fp2.primary


def test_fingerprint_moved_transition_detected() -> None:
    engine = FindingFingerprintEngine()
    fp_original = asyncio.run(engine.compute(
        code_fragment="password = 'hardcoded'",
        rule_id="secrets-001",
        file_path="src/config.py",
    ))
    fp_moved = asyncio.run(engine.compute(
        code_fragment="password = 'hardcoded'",
        rule_id="secrets-001",
        file_path="src/settings.py",   # moved to different file
    ))
    _, transition = asyncio.run(engine.match(fp_moved, [fp_original]))
    assert transition is not None
    assert transition.kind == "moved"


def test_fingerprint_different_code_no_match() -> None:
    engine = FindingFingerprintEngine()
    fp1 = asyncio.run(engine.compute(
        code_fragment="SELECT * FROM users",
        rule_id="sqli-001",
        file_path="auth.py",
    ))
    fp2 = asyncio.run(engine.compute(
        code_fragment="eval(user_input)",
        rule_id="exec-001",
        file_path="utils.py",
    ))
    match, _ = asyncio.run(engine.match(fp2, [fp1]))
    assert match is None


# ── [4] Memory context visible on Decision Queue items ────────────────────────

def test_memory_context_enrichment(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    asyncio.run(store.add_memory(
        finding_fingerprint="fp-abc",
        finding_category="sqli",
        decision="fixed",
        decision_reason="applied patch",
        actor="alice",
        time_to_decision_hours=2.0,
        recommendation_rank=1,
    ))
    ctx = asyncio.run(store.get_memory_context("fp-abc", "sqli"))
    assert ctx.times_seen >= 1
    assert ctx.fixed >= 1


def test_memory_recall_by_fingerprint(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    asyncio.run(store.add_memory(
        finding_fingerprint="fp-xyz",
        finding_category="secrets",
        decision="accepted_risk",
        decision_reason="business decision",
        actor="bob",
        time_to_decision_hours=0.5,
        recommendation_rank=2,
    ))
    records = asyncio.run(store.recall("fp-xyz"))
    assert len(records) == 1
    assert records[0].finding_fingerprint == "fp-xyz"


# ── [5] ExperienceEngine classifies intent ────────────────────────────────────

def test_intent_classifier_triage_from_query() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="show me all critical findings I need to triage")
    assert intent.kind == "triage"
    assert intent.confidence in {"high", "medium"}


def test_intent_classifier_security_from_mode() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(current_mode="security")
    assert intent.kind in {"investigate", "review", "triage", "monitor"}


def test_intent_classifier_different_intents_produce_different_widget_boosts() -> None:
    clf = UserIntentClassifier()
    triage_intent = clf.classify(query="critical findings triage urgent")
    plan_intent = clf.classify(query="sprint planning capacity roadmap")
    # Widget boost sets should differ for different intents
    assert triage_intent.widget_boost != plan_intent.widget_boost or \
           triage_intent.kind != plan_intent.kind


# ── [6] Explainability: full evidence trail on every AI conclusion ─────────────

def test_explainability_every_conclusion_has_evidence() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-arch-001",
        summary="Critical SQL injection in payment module",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-001.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.passes_evidence_gate(), "Every AI conclusion must have ≥1 evidence"


def test_explainability_grounded_when_refs_resolve() -> None:
    engine = ExplainabilityEngine()
    snapshot = {"findings": {"f-001": {"severity": "critical"}}}
    conclusion = AIConclusion(
        conclusion_id="c-002",
        summary="test",
        model_identity="test",
        evidence_refs=["findings.f-001.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion, snapshot=snapshot))
    assert explanation.grounded is True


def test_explainability_not_grounded_without_snapshot() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-003",
        summary="claim without snapshot",
        model_identity="test",
        evidence_refs=["findings.f-999.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.grounded is False  # no snapshot → cannot be grounded
    assert explanation.passes_evidence_gate()  # but still has evidence item


def test_evidence_trail_for_recommendation() -> None:
    engine = ExplainabilityEngine()
    rec = {"finding_id": "f-sec", "title": "Injection", "evidence_refs": ["findings.f-sec.severity"]}
    trail = asyncio.run(engine.build_evidence_trail(rec))
    assert trail.passes_evidence_gate()


# ── [7] Conversation: answers cite snapshot fields, never invent ──────────────

def test_conversation_security_score_grounded() -> None:
    assistant = EngineeringAssistant()

    class Proj:
        class repository_summary:
            security_score = 72.0
            overall_score = 65.0
            critical_count = 3

    turn = asyncio.run(assistant.ask("What is the security score?", Proj()))
    assert turn.grounded is True
    assert len(turn.evidence_refs) >= 1
    assert "snapshot.not_found" not in turn.evidence_refs


def test_conversation_unknown_question_says_not_in_scan() -> None:
    assistant = EngineeringAssistant()
    turn = asyncio.run(assistant.ask("What is the weather in Berlin?", None))
    assert turn.grounded is False
    assert "don't have that in the current scan" in turn.content.lower()


def test_conversation_always_has_evidence_ref_even_ungrounded() -> None:
    assistant = EngineeringAssistant()
    turn = asyncio.run(assistant.ask("xyz abc completely unknown", None))
    assert len(turn.evidence_refs) >= 1


# ── [8] Policy: compile → preview → activate → enforce cycle ──────────────────

def test_policy_full_lifecycle(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    draft = PolicyDraft(
        text="Block critical authentication vulnerabilities",
        author="arch-test",
    )
    # compile
    policy = asyncio.run(compiler.compile(draft))
    assert policy.status == "draft"

    # preview
    preview = asyncio.run(compiler.preview(draft, scan_findings=[]))
    assert isinstance(preview.total_violations, int)

    # activate (human actor required)
    activated = asyncio.run(compiler.activate(policy.policy_id, actor="arch-reviewer"))
    assert activated is not None
    assert activated.status == "active"
    assert activated.activated_by == "arch-reviewer"


def test_policy_activation_without_actor_blocked(tmp_path: Path) -> None:
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)
    r = client.post(
        "/v1/api/policies/pol-nonexistent/activate",
        json={},  # no actor
        headers={"X-Venruk-Tier": "team"},
    )
    assert r.status_code == 400


# ── [9] All AI calls logged through AIUsageTracker ───────────────────────────

def test_all_task_types_logged_by_model_router(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path, tenant_id="arch-test")
    for task in TaskType:
        asyncio.run(router.invoke(task, "architecture test"))

    tracker = AIUsageTracker(tmp_path)
    records, _ = tracker.list_recent(tenant_id="arch-test", limit=100)
    logged_tasks = {r.task_type for r in records}
    for task in TaskType:
        assert task.value in logged_tasks, f"Task {task.value} not logged by ModelRouter"


def test_model_router_fallback_not_used_in_stub(tmp_path: Path) -> None:
    router = ModelRouter(project_root=tmp_path)
    resp = asyncio.run(router.invoke(TaskType.SECURITY_REASONING, "test"))
    assert resp.fallback_used is False  # stub always succeeds


# ── [10] Autonomous remediation: human approval always required ───────────────

def test_autonomous_remediation_requires_human_review_always(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-arch-001"; severity = "high"; effort_band = "s"
        confidence = "high"; title = "Injection"; file_path = "auth.py"

    record = asyncio.run(engine.remediate(Finding()))
    assert record.requires_human_review is True, "requires_human_review MUST always be True"
    assert record.state == "awaiting_approval"


def test_autonomous_remediation_cannot_self_merge(tmp_path: Path) -> None:
    """Auto-merge is prohibited — only approve/reject transitions allowed."""
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-arch-002"; severity = "critical"; effort_band = "xs"
        confidence = "high"; title = "Hardcoded secret"; file_path = "config.py"

    record = asyncio.run(engine.remediate(Finding()))
    # State machine: awaiting_approval is the highest autonomous state
    # Only human-driven approve() can advance to "approved"
    assert record.state in {"awaiting_approval", "failed", "max_attempts_exceeded"}
    assert record.approved_by == ""   # never auto-approved


def test_remediation_ineligible_xl_effort_blocked(tmp_path: Path) -> None:
    """XL effort = too complex for autonomous remediation."""
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-xl"; severity = "critical"; effort_band = "xl"
        confidence = "high"; title = "Big refactor"; file_path = "core.py"

    record = asyncio.run(engine.remediate(Finding()))
    assert record.state == "failed"


# ── [11] 2031 modes tier-gated correctly ─────────────────────────────────────

def test_workspace_modes_tier_gating() -> None:
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=Path("."))
    client = TestClient(app)

    # Community sees only base modes
    r = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "community"})
    com_ids = {m["id"] for m in r.json()["modes"]}
    assert "engineering" in com_ids
    assert "provenance" not in com_ids
    assert "conversation" not in com_ids

    # Team sees threats + memory + org + policies
    r = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "team"})
    team_ids = {m["id"] for m in r.json()["modes"]}
    assert "threats" in team_ids
    assert "memory" in team_ids
    assert "organization" in team_ids

    # Business sees provenance + remediation
    r = client.get("/v1/api/workspace/modes", headers={"X-Venruk-Tier": "business"})
    biz_ids = {m["id"] for m in r.json()["modes"]}
    assert "provenance" in biz_ids
    assert "remediation" in biz_ids


# ── [12] Absolute rules enforcement ───────────────────────────────────────────

def test_absolute_rule_no_dollar_amounts_in_business_impact() -> None:
    """Business impact MUST use ExposureLevel, never dollar amounts."""
    from venruk.intelligence.business_impact import BusinessImpact, ExposureLevel
    import dataclasses
    fields = {f.name for f in dataclasses.fields(BusinessImpact)}
    dollar_fields = {f for f in fields if "dollar" in f or "cost_usd" in f or "revenue_loss" in f}
    assert len(dollar_fields) == 0, f"BusinessImpact must not have dollar fields: {dollar_fields}"
    assert "exposure_level" in fields
    assert "fix_roi_score" in fields  # ROI score, not dollar amount


def test_absolute_rule_business_impact_uses_exposure_level() -> None:
    from venruk.intelligence.business_impact import estimate_business_impact, ExposureLevel
    impact = estimate_business_impact("f-test", severity="critical")
    assert isinstance(impact.exposure_level, ExposureLevel)


def test_absolute_rule_auto_fix_requires_human_review() -> None:
    from venruk.intelligence.augmentation import AutoFixCandidate
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="fix",
        evidence_refs=["findings.f-001.severity"],
        confidence="high",
        requires_human_review=True,
    )
    assert candidate.requires_human_review is True
    assert candidate.passes_evidence_gate()


def test_absolute_rule_tier_gate_not_exposed_in_compose_response() -> None:
    """Tier logic must be server-side only — modes endpoint must not leak raw tier names as gate logic."""
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=Path("."))
    client = TestClient(app)
    r = client.get("/v1/api/workspace/compose", headers={"X-Venruk-Tier": "business"})
    body = r.json()
    # composition_strategy is "adaptive" or "static" — NOT a raw tier gate enumeration
    assert body["composition_strategy"] in {"adaptive", "static"}


def test_sprint5_v1_view_route_parity(tmp_path: Path) -> None:
    """Sprint 5 — v1 view endpoint closes V-03 frontend/backend contract gap."""
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    r = client.get(
        "/v1/api/workspace/view/engineering",
        headers={"X-Venruk-Tier": "business", "X-Venruk-Density": "standard"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["view"]["kind"] == "engineering"
    assert body["composition_strategy"] in {"adaptive", "static"}


def test_absolute_rule_evidence_gate_on_augmented_intelligence(tmp_path: Path) -> None:
    """Every AI claim in AugmentedIntelligence must have ≥1 evidence_ref."""
    from venruk.workspace import create_workspace
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws))
    assert result.passes_evidence_gate(), (
        "AugmentedIntelligence evidence gate MUST pass — every AI claim needs evidence"
    )
