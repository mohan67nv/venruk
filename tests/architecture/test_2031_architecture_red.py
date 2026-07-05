"""
Y37 — 2031 RC Architecture Tests (RED path).

Named per convention: test_*_red.py = system rejects invalid inputs / enforces contracts.
Tests that the ABSOLUTE RULES from FINAL_VENRUK_2031.md are enforced.

Every test here documents a prohibited behaviour:
- AI claims without evidence must fail the gate
- Community tier must not access Business+ domains
- Autonomous merge without human is impossible
- Policy activation without actor is rejected
- ModelRouter never bypassed
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from venruk.intelligence.augmentation import (
    AugmentedBrief,
    AugmentedDecision,
    AugmentedDecisionQueue,
    AugmentedIntelligence,
    AutoFixCandidate,
)
from venruk.reasoning import ExplainabilityEngine, AIConclusion
from venruk.fixes.autonomous import AutonomousRemediationEngine
from venruk.governance.natural_language import PolicyCompiler, PolicyDraft


# ── AI claim evidence gate: zero evidence → gate fails ───────────────────────

def test_red_augmented_brief_without_evidence_fails_gate() -> None:
    """AugmentedBrief with empty evidence_refs must NOT pass the gate."""
    brief = AugmentedBrief(
        narrative="Some AI narrative",
        evidence_refs=[],           # PROHIBITED: no evidence
        confidence="high",
        model_identity="test",
        deterministic_fallback="fallback",
    )
    assert brief.passes_evidence_gate() is False


def test_red_augmented_decision_without_evidence_fails_gate() -> None:
    """AugmentedDecision with empty evidence_refs must NOT pass the gate."""
    decision = AugmentedDecision(
        finding_id="f-001",
        action="fix",
        ai_rationale="fix it",
        evidence_refs=[],           # PROHIBITED: no evidence
        original_rank=1,
        ai_rank=1,
        confidence="high",
    )
    assert decision.passes_evidence_gate() is False


def test_red_auto_fix_without_evidence_fails_gate() -> None:
    """AutoFixCandidate with empty evidence_refs must NOT pass the gate."""
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="fix",
        evidence_refs=[],           # PROHIBITED: no evidence
        confidence="high",
        requires_human_review=True,
    )
    assert candidate.passes_evidence_gate() is False


def test_red_auto_fix_human_review_false_fails_gate() -> None:
    """AutoFixCandidate with requires_human_review=False must NOT pass the gate.
    Human approval is an ABSOLUTE RULE — no exceptions, ever.
    """
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="fix",
        evidence_refs=["findings.f-001.severity"],
        confidence="high",
        requires_human_review=False,  # PROHIBITED
    )
    assert candidate.passes_evidence_gate() is False


def test_red_augmented_intelligence_with_bad_decisions_fails_gate() -> None:
    """AugmentedIntelligence with any unevidenced claim must fail overall gate."""
    good_brief = AugmentedBrief(
        narrative="narrative",
        evidence_refs=["workspace.findings.count"],
        confidence="high",
        model_identity="det-v1",
        deterministic_fallback="",
    )
    bad_decision = AugmentedDecision(
        finding_id="f-001",
        action="fix",
        ai_rationale="reason",
        evidence_refs=[],  # no evidence → gate fails
        original_rank=1,
        ai_rank=1,
        confidence="high",
    )
    result = AugmentedIntelligence(
        brief=good_brief,
        decision_queue=AugmentedDecisionQueue(
            decisions=[bad_decision],
            rerank_rationale="test",
            model_identity="test",
        ),
        autofix_candidates=[],
        model_identity="test",
    )
    assert result.passes_evidence_gate() is False


# ── Domain access control: community must be blocked from Business+ domains ───

def _make_client(tmp_path: Path) -> TestClient:
    from fastapi import FastAPI
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    return TestClient(app, raise_server_exceptions=False)


def test_red_community_blocked_from_conversation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r = client.post(
        "/v1/api/conversation/ask",
        json={"question": "hello", "projection": {}},
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403, "Community tier must be blocked from Conversation domain"


def test_red_community_blocked_from_provenance(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r = client.get(
        "/v1/api/workspace/provenance",
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403, "Community tier must be blocked from Provenance domain"


def test_red_free_blocked_from_organization(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r = client.get(
        "/v1/api/organization/health",
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403, "Community tier must be blocked from Organization domain"


def test_red_free_blocked_from_prediction(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r = client.get(
        "/v1/api/workspace/predictions",
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403, "Community tier must be blocked from Prediction domain"


def test_red_403_response_is_problem_detail_format(tmp_path: Path) -> None:
    """403 responses must follow RFC 9457 ProblemDetail format."""
    client = _make_client(tmp_path)
    r = client.get(
        "/v1/api/organization/health",
        headers={"X-Venruk-Tier": "community"},
    )
    assert r.status_code == 403
    body = r.json()
    detail = body.get("detail", body)
    # FastAPI wraps HTTPException detail; check the nested structure
    if isinstance(detail, dict):
        assert "type" in detail or "status" in detail, (
            f"403 must be ProblemDetail format, got: {detail}"
        )


# ── Autonomous remediation: no auto-merge ─────────────────────────────────────

def test_red_remediation_ineligible_xl_never_reaches_awaiting(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-xl-red"; severity = "critical"
        effort_band = "xl"          # too complex
        confidence = "high"; title = "Big refactor"; file_path = "core.py"

    record = asyncio.run(engine.remediate(Finding()))
    assert record.state != "awaiting_approval", (
        "XL effort findings must never reach awaiting_approval"
    )


def test_red_remediation_max_attempts_blocks_further_tries(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-limit-red"; severity = "high"
        effort_band = "s"; confidence = "high"
        title = "Test"; file_path = "x.py"

    for _ in range(3):
        asyncio.run(engine.remediate(Finding()))

    record = asyncio.run(engine.remediate(Finding()))
    assert record.state == "max_attempts_exceeded", (
        "4th attempt on same finding must be blocked"
    )


def test_red_remediation_low_confidence_never_queued(tmp_path: Path) -> None:
    engine = AutonomousRemediationEngine(tmp_path)

    class Finding:
        id = "f-low-conf-red"; severity = "critical"
        effort_band = "xs"; confidence = "low"  # low confidence → ineligible
        title = "Uncertain"; file_path = "y.py"

    record = asyncio.run(engine.remediate(Finding()))
    assert record.state == "failed", "Low confidence findings must be rejected"


# ── Policy: activation requires actor ─────────────────────────────────────────

def test_red_policy_activation_without_actor_rejected(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    r = client.post(
        "/v1/api/policies/pol-test/activate",
        json={},   # no actor
        headers={"X-Venruk-Tier": "team"},
    )
    assert r.status_code == 400, "Policy activation without actor must return 400"


def test_red_policy_activate_unknown_id_not_found(tmp_path: Path) -> None:
    compiler = PolicyCompiler(tmp_path)
    result = asyncio.run(compiler.activate("pol-does-not-exist", actor="alice"))
    assert result is None, "Activating non-existent policy must return None, not raise"


# ── Explainability gate ────────────────────────────────────────────────────────

def test_red_explanation_grounded_false_without_snapshot() -> None:
    """Without a snapshot, explanations MUST NOT be marked grounded."""
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-red",
        summary="claim",
        model_identity="test",
        evidence_refs=["findings.f-001.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion, snapshot=None))
    assert explanation.grounded is False, (
        "Explanation must not be marked grounded when no snapshot provided"
    )


def test_red_explanation_bad_refs_not_validated() -> None:
    """Evidence refs that don't exist in snapshot must be validated=False."""
    engine = ExplainabilityEngine()
    snapshot = {"findings": {"f-001": {"severity": "high"}}}
    conclusion = AIConclusion(
        conclusion_id="c-bad-ref",
        summary="claim",
        model_identity="test",
        evidence_refs=["findings.f-999.severity"],  # non-existent ref
    )
    explanation = asyncio.run(engine.explain(conclusion, snapshot=snapshot))
    validated_refs = [e for e in explanation.evidence if e.validated]
    assert len(validated_refs) == 0, (
        "Non-existent snapshot refs must be validated=False"
    )


# ── Fingerprint: different code never matches ─────────────────────────────────

def test_red_fingerprint_different_vulnerabilities_no_match() -> None:
    from venruk.intelligence.fingerprint import FindingFingerprintEngine
    engine = FindingFingerprintEngine()
    fp_sqli = asyncio.run(engine.compute(
        code_fragment="SELECT * FROM users WHERE id = input",
        rule_id="sqli-001",
        file_path="auth.py",
    ))
    fp_xss = asyncio.run(engine.compute(
        code_fragment="document.innerHTML = userInput",
        rule_id="xss-001",
        file_path="frontend.js",
    ))
    match, _ = asyncio.run(engine.match(fp_xss, [fp_sqli]))
    assert match is None, "Completely different vulnerabilities must not match"
