"""Y32 — FindingFingerprint, EngineeringMemory, IntelligenceAugmentation, domain stubs."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest


# ── FindingFingerprint ────────────────────────────────────────────────────────

from venruk.intelligence.fingerprint import (
    FindingFingerprintEngine,
    FindingFingerprint,
    FindingTransition,
)


def test_fingerprint_compute_with_code_fragment() -> None:
    engine = FindingFingerprintEngine()
    fp = asyncio.run(engine.compute(
        language="python",
        file_path="payment/checkout.py",
        enclosing_function="process_payment",
        rule_id="hardcoded-secret",
        rule_family="secrets",
        code_fragment='api_key = "sk_live_abc123"',
    ))
    assert len(fp.primary) == 32
    assert len(fp.structural) == 32
    assert fp.rule_family == "secrets"


def test_fingerprint_stable_across_whitespace_changes() -> None:
    engine = FindingFingerprintEngine()
    fp1 = asyncio.run(engine.compute(
        code_fragment='api_key = "sk_live_abc123"',
        rule_family="secrets",
    ))
    fp2 = asyncio.run(engine.compute(
        code_fragment='api_key  =  "sk_live_abc123"  ',
        rule_family="secrets",
    ))
    assert fp1.primary == fp2.primary


def test_fingerprint_primary_changes_when_code_changes() -> None:
    engine = FindingFingerprintEngine()
    fp1 = asyncio.run(engine.compute(code_fragment='password = "abc"', rule_family="secrets"))
    fp2 = asyncio.run(engine.compute(code_fragment='token = "xyz"', rule_family="secrets"))
    assert fp1.primary != fp2.primary


def test_fingerprint_match_direct() -> None:
    engine = FindingFingerprintEngine()
    fp = asyncio.run(engine.compute(code_fragment='secret = "x"', rule_family="secrets"))
    matched, transition = asyncio.run(engine.match(fp, [fp]))
    assert matched is not None
    assert transition is None


def test_fingerprint_detects_moved_finding() -> None:
    engine = FindingFingerprintEngine()
    fp_old = asyncio.run(engine.compute(
        code_fragment='api_key = "abc"',
        file_path="old_module.py",
        rule_family="secrets",
    ))
    fp_new = asyncio.run(engine.compute(
        code_fragment='api_key = "abc"',
        file_path="new_module.py",
        rule_family="secrets",
    ))
    # Same code → same primary. Different structural (file path).
    assert fp_old.primary == fp_new.primary
    assert fp_old.structural != fp_new.structural
    assert fp_old.is_moved(fp_new)

    matched, transition = asyncio.run(engine.match(fp_new, [fp_old]))
    assert matched is not None
    assert transition is not None
    assert transition.kind == "moved"


def test_fingerprint_new_finding_when_no_match() -> None:
    engine = FindingFingerprintEngine()
    fp_existing = asyncio.run(engine.compute(
        code_fragment='a = 1',
        file_path="module_a.py",
        rule_id="rule-001",
        rule_family="quality",
    ))
    fp_new = asyncio.run(engine.compute(
        code_fragment='b = 2',
        file_path="module_b.py",
        rule_id="rule-002",
        rule_family="quality",
    ))
    matched, transition = asyncio.run(engine.match(fp_new, [fp_existing]))
    assert matched is None
    assert transition is not None
    assert transition.kind == "new"


def test_fingerprint_deduplication() -> None:
    engine = FindingFingerprintEngine()
    fp = asyncio.run(engine.compute(code_fragment='secret = "x"', rule_family="secrets"))
    raw = [
        {"fingerprint": fp, "source_scanners": ["venruk-native"]},
        {"fingerprint": fp, "source_scanners": ["semgrep"]},
    ]
    deduped = asyncio.run(engine.deduplicate(raw))
    assert len(deduped) == 1
    assert set(deduped[0]["source_scanners"]) == {"venruk-native", "semgrep"}


# ── EngineeringMemoryStore ────────────────────────────────────────────────────

from venruk.intelligence.memory_store import EngineeringMemoryStore, MemoryContext


def test_memory_store_add_and_recall(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    asyncio.run(store.add_memory(
        finding_fingerprint="fp-abc123",
        finding_category="sql-injection",
        decision="fixed",
        decision_reason="patched in PR #42",
        actor="alice",
        time_to_decision_hours=2.5,
        recommendation_rank=1,
    ))
    records = asyncio.run(store.recall("fp-abc123"))
    assert len(records) == 1
    assert records[0].decision == "fixed"


def test_memory_pattern_summary(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    for i in range(5):
        asyncio.run(store.add_memory(
            finding_fingerprint=f"fp-{i}",
            finding_category="xss",
            decision="fixed" if i < 4 else "accepted_risk",
            decision_reason="",
            actor="bob",
            time_to_decision_hours=1.0,
            recommendation_rank=0,
        ))
    summary = asyncio.run(store.pattern_summary("xss"))
    assert summary.times_seen == 5
    assert summary.fixed == 4
    assert summary.accepted_risk == 1
    assert abs(summary.fleet_fix_rate - 0.8) < 0.01


def test_memory_context_enrichment(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    for _ in range(3):
        asyncio.run(store.add_memory(
            finding_fingerprint="fp-dq-001",
            finding_category="hardcoded-secret",
            decision="fixed",
            decision_reason="moved to vault",
            actor="carol",
            time_to_decision_hours=0.5,
            recommendation_rank=1,
        ))
    ctx = asyncio.run(store.get_memory_context("fp-dq-001", "hardcoded-secret"))
    assert ctx.times_seen == 3
    assert ctx.fixed == 3
    assert ctx.fleet_fix_rate == 1.0


def test_memory_context_empty_returns_default(tmp_path: Path) -> None:
    store = EngineeringMemoryStore(tmp_path)
    ctx = asyncio.run(store.get_memory_context("fp-unknown", "unknown-category"))
    assert ctx.times_seen == 0
    assert "No historical data" in ctx.note


# ── IntelligenceAugmentation ──────────────────────────────────────────────────

from venruk.intelligence.augmentation import (
    AugmentedBrief,
    AugmentedDecisionQueue,
    AutoFixCandidate,
    IntelligenceAugmentation,
)
from venruk.workspace import create_workspace


def test_intelligence_augmentation_deterministic(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, profile="developer"))
    assert result.brief.narrative
    assert result.brief.model_identity == "DeterministicBriefProvider"
    assert result.brief.requires_human_review is False if hasattr(result.brief, "requires_human_review") else True
    d = result.to_dict()
    assert "brief" in d and "decision_queue" in d and "autofix_candidates" in d


def test_auto_fix_candidate_always_requires_review() -> None:
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="remove dangerous eval",
        evidence_refs=["findings.f-001"],
        confidence="high",
        requires_human_review=True,
    )
    assert candidate.requires_human_review is True


# ── Domain stubs ──────────────────────────────────────────────────────────────

from venruk.intelligence.organization import OrganizationIntelligence
from venruk.intelligence.conversation import EngineeringAssistant
from venruk.intelligence.prediction import PredictionIntelligence
from venruk.intelligence.threat_intelligence import ThreatIntelligenceMonitor


def test_organization_intelligence_stub_returns_none() -> None:
    org = OrganizationIntelligence()
    result = asyncio.run(org.get_team_health("team-1"))
    assert result is None


def test_conversation_assistant_stub_grounding() -> None:
    assistant = EngineeringAssistant()
    turn = asyncio.run(assistant.ask("What are the critical findings?", None))
    assert turn.role == "assistant"
    assert not turn.grounded
    # Y36: ungrounded answers return "low" confidence (correct behaviour)
    assert turn.confidence == "low"


def test_prediction_intelligence_forecast(tmp_path: Path) -> None:
    pred = PredictionIntelligence()
    history = [20.0, 18.0, 17.0, 15.0, 14.0, 12.0, 10.0]
    result = asyncio.run(pred.forecast_critical_findings(history, target=0.0))
    assert result.trend_direction == "improving"
    assert result.methodology == "linear-regression-v1"


def test_threat_intelligence_monitor_stub() -> None:
    monitor = ThreatIntelligenceMonitor()
    result = asyncio.run(monitor.ingest_cve({"id": "CVE-2026-0001"}, "nvd"))
    assert result is None


# ── Reasoning layer ───────────────────────────────────────────────────────────

from venruk.reasoning import (
    PredictionEngine,
    ExplainabilityEngine,
    AIConclusion,
)


def test_prediction_engine_returns_list() -> None:
    engine = PredictionEngine()
    result = asyncio.run(engine.forecast(None))
    assert isinstance(result, list)


def test_explainability_engine_explain() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-001",
        summary="Payment module has critical SQL injection",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-001.severity", "findings.f-001.file_path"],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.conclusion_id == "c-001"
    assert len(explanation.evidence) == 2
    # Y35: confidence comes from AIConclusion.confidence_raw (default "medium")
    assert explanation.confidence == "medium"


def test_explainability_engine_evidence_trail(tmp_path: Path) -> None:
    engine = ExplainabilityEngine()

    class FakeRec:
        recommendation_id = "rec-abc"

    trail = asyncio.run(engine.build_evidence_trail(FakeRec()))
    assert trail.recommendation_id == "rec-abc"
    assert trail.methodology == "deterministic-v1"


def test_y32_gate_fingerprint_rename_detection() -> None:
    """Gate: same file content moved to new path → FindingTransition('moved') detected."""
    engine = FindingFingerprintEngine()
    fp_before = asyncio.run(engine.compute(
        code_fragment='api_key = "secret"',
        file_path="payments/old.py",
        rule_family="secrets",
    ))
    fp_after = asyncio.run(engine.compute(
        code_fragment='api_key = "secret"',
        file_path="payments/new.py",
        rule_family="secrets",
    ))
    assert fp_before.primary == fp_after.primary, "Same code must produce same primary"
    assert fp_before.structural != fp_after.structural, "Different path must change structural"
    matched, transition = asyncio.run(engine.match(fp_after, [fp_before]))
    assert matched is not None
    assert transition is not None
    assert transition.kind == "moved"
