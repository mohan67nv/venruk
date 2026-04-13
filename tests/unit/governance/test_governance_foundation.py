"""Unit tests — Governance policy foundation (Sprint P5-4)."""
from __future__ import annotations

import time

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.governance import (
    GovernancePipeline,
    PolicyEvaluationPipeline,
    get_policy_registry,
    load_builtin_policies,
    reset_policy_registry,
)
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.specialists import SpecialistAnalysisPipeline


@pytest.fixture(autouse=True)
def _clean() -> None:
    reset_policy_registry()
    yield
    reset_policy_registry()


def _finding() -> Finding:
    return Finding(
        id="f-eval",
        title="Use of eval()",
        description="eval detected",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="app.py", start_line=2, end_line=2),
        rule_id="CC-PY2-001",
        scanner="sast",
    )


def test_builtin_policies_register() -> None:
    registry = get_policy_registry()
    load_builtin_policies(registry)
    assert registry.count == 11
    assert "policy.compliance" in registry.identifiers


def test_policy_registry_lookup_under_50ms() -> None:
    registry = get_policy_registry()
    load_builtin_policies(registry)
    start = time.perf_counter()
    for _ in range(100):
        registry.get("policy.compliance")
        registry.get("policy.dependency")
    ms = (time.perf_counter() - start) * 1000
    assert ms < 50, f"Registry lookup {ms:.1f}ms exceeds 50ms budget"


def test_governed_recommendation_has_policy_results() -> None:
    spec = SpecialistAnalysisPipeline().run_on_findings([_finding()], repo_id="demo")
    gov = GovernancePipeline().run(spec)
    assert isinstance(gov.payload, GovernanceAnalysisPayload)
    assert gov.payload.recommendation_count >= 1
    rec = gov.payload.recommendations[0]
    assert rec.policy_results
    assert rec.governance.risk_classification
    assert rec.governed_id.startswith("gov.")
    assert rec.recommendation.evidence.files


def test_policy_evaluation_latency() -> None:
    spec = SpecialistAnalysisPipeline().run_on_findings([_finding()], repo_id="demo")
    payload = spec.payload
    evaluator = PolicyEvaluationPipeline()
    start = time.perf_counter()
    for rec in payload.recommendations:
        evaluator.evaluate_recommendation(rec)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 200, f"Policy eval {ms:.1f}ms exceeds 200ms budget"


def test_trust_metadata_on_governed_rec() -> None:
    spec = SpecialistAnalysisPipeline().run_on_findings([_finding()], repo_id="demo")
    gov = GovernancePipeline().run(spec)
    rec = gov.payload.recommendations[0]
    assert rec.provenance.engine_name == "governance"
    assert rec.recommendation.provenance.engine_name == "specialist"
    for pr in rec.policy_results:
        assert pr.provenance.engine_name == "governance-policy"
