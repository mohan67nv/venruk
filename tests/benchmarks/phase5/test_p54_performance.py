"""P5-4 performance validation — governance layer."""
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
    get_policy_registry,
    load_builtin_policies,
    reset_policy_registry,
)
from venruk.specialists import SpecialistAnalysisPipeline


@pytest.fixture(autouse=True)
def _clean() -> None:
    reset_policy_registry()
    yield
    reset_policy_registry()


def _finding() -> Finding:
    return Finding(
        id="f1",
        title="eval usage",
        description="eval",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="a.py", start_line=1, end_line=1),
        rule_id="CC-PY2-001",
        scanner="sast",
    )


@pytest.mark.phase5_sla
def test_policy_registry_build_under_100ms() -> None:
    reg = get_policy_registry()
    start = time.perf_counter()
    load_builtin_policies(reg)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 100
    assert reg.count == 11


@pytest.mark.phase5_sla
def test_governance_overhead_under_500ms() -> None:
    findings = [_finding() for _ in range(10)]
    spec = SpecialistAnalysisPipeline().run_on_findings(findings, repo_id="demo")
    start = time.perf_counter()
    GovernancePipeline().run(spec)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 500, f"Governance overhead {ms:.1f}ms exceeds 500ms budget"
