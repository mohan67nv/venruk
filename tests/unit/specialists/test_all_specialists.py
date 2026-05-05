"""Validate all seven built-in specialists produce recommendations."""
from __future__ import annotations

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.specialists import SpecialistAnalysisPipeline


def _f(
    *,
    category: FindingCategory,
    rule_id: str,
    scanner: str,
    title: str,
    file_path: str = "app.py",
) -> Finding:
    return Finding(
        id=f"find-{rule_id}",
        title=title,
        description=title,
        severity=Severity.MEDIUM,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner=scanner,
    )


def test_all_seven_specialists_produce_recommendations() -> None:
    findings = [
        _f(category=FindingCategory.SECURITY, rule_id="CC-SEC-001", scanner="sast", title="eval"),
        _f(
            category=FindingCategory.DEPENDENCY,
            rule_id="DEP-CVE-001",
            scanner="dependencies",
            title="Vuln pkg",
            file_path="pyproject.toml",
        ),
        _f(
            category=FindingCategory.QUALITY,
            rule_id="DOC-001",
            scanner="quality",
            title="Missing docstring",
        ),
        _f(
            category=FindingCategory.SECURITY,
            rule_id="CC-TEST-001",
            scanner="sast",
            title="Needs test coverage",
        ),
        _f(
            category=FindingCategory.ARCHITECTURE,
            rule_id="ARCH-001",
            scanner="architecture",
            title="God class coupling",
        ),
        _f(
            category=FindingCategory.QUALITY,
            rule_id="PERF-001",
            scanner="quality",
            title="Slow loop performance issue",
        ),
        _f(
            category=FindingCategory.SECURITY,
            rule_id="CC-TF2-001",
            scanner="terraform",
            title="S3 public ACL",
            file_path="main.tf",
        ),
    ]
    result = SpecialistAnalysisPipeline().run_on_findings(findings, repo_id="demo")
    invoked = set(result.payload.specialists_invoked)
    expected = {
        "specialist.security",
        "specialist.dependencies",
        "specialist.documentation",
        "specialist.testing",
        "specialist.architecture",
        "specialist.performance",
        "specialist.iac",
    }
    assert expected.issubset(invoked), f"Missing specialists: {expected - invoked}"
