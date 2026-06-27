"""Unit tests — Specialist registry and models (Sprint P5-3)."""
from __future__ import annotations

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.specialists import (
    SpecialistAnalysisPipeline,
    get_specialist_registry,
    reset_specialist_registry,
)
from venruk.specialists.builtin import load_builtin_specialists
from venruk.specialists.models import SpecialistAnalysisPayload


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    reset_specialist_registry()
    yield
    reset_specialist_registry()


def _finding(
    *,
    category: FindingCategory = FindingCategory.SECURITY,
    rule_id: str = "CC-PY2-001",
    scanner: str = "sast",
    title: str = "Use of eval()",
) -> Finding:
    return Finding(
        id=f"find-{rule_id}",
        title=title,
        description=title,
        severity=Severity.HIGH,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="app.py", start_line=10, end_line=10),
        rule_id=rule_id,
        scanner=scanner,
    )


def test_builtin_specialists_register() -> None:
    registry = get_specialist_registry()
    load_builtin_specialists(registry)
    assert registry.count == 7
    ids = set(registry.identifiers)
    assert "specialist.security" in ids
    assert "specialist.dependencies" in ids
    assert "specialist.iac" in ids


def test_specialist_metadata_fields() -> None:
    registry = get_specialist_registry()
    load_builtin_specialists(registry)
    meta = registry.get("specialist.security").metadata
    assert meta.confidence_model
    assert meta.evidence_requirements
    assert "security" in meta.supported_finding_types


def test_pipeline_produces_structured_recommendation() -> None:
    findings = [_finding()]
    result = SpecialistAnalysisPipeline().run_on_findings(
        findings, scan_id="scan-1", repo_id="demo"
    )
    assert result.scan_id == "scan-1"
    assert isinstance(result.payload, SpecialistAnalysisPayload)
    assert result.payload.recommendation_count >= 1
    rec = result.payload.recommendations[0]
    assert rec.evidence.files
    assert rec.evidence.rules
    assert rec.evidence.explanation
    assert rec.evidence.impact
    assert rec.evidence.remediation
    assert rec.specialist_source == "specialist.security"
    assert rec.recommendation_id.startswith("rec.")


def test_dependency_specialist_routes() -> None:
    dep = _finding(
        category=FindingCategory.DEPENDENCY,
        rule_id="DEP-CVE-001",
        scanner="dependencies",
        title="Vulnerable requests",
    )
    dep.metadata["package"] = "requests"
    result = SpecialistAnalysisPipeline().run_on_findings([dep], repo_id="demo")
    sources = {r.specialist_source for r in result.payload.recommendations}
    assert "specialist.dependencies" in sources


def test_no_free_text_only_recommendations() -> None:
    findings = [_finding(), _finding(rule_id="CC-PY2-002")]
    result = SpecialistAnalysisPipeline().run_on_findings(findings, repo_id="demo")
    for rec in result.payload.recommendations:
        assert len(rec.evidence.items) >= 3
        assert rec.evidence.files
        assert rec.evidence.rules
