"""Integration tests for Tier 1 nervous system wiring."""
from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def mini_project(tmp_path: Path) -> Path:
    (tmp_path / "main.py").write_text('print("hello")\n')
    return tmp_path


def test_normalize_scanner_modules_aliases():
    from venruk.core.constants import normalize_scanner_modules

    assert normalize_scanner_modules(["k8s", "iac"]) == ["kubernetes", "terraform"]


def test_deployment_profile_gates():
    from venruk.app.deployment_profile import DeploymentProfile

    assert DeploymentProfile.SOLO.enables_gen2 is False
    assert DeploymentProfile.TEAM.enables_gen2 is True
    assert DeploymentProfile.ORGANIZATION.enables_gen3 is True


def test_policy_engine_blocks_critical(mini_project):
    from venruk.core.models import Finding, Location, ScanResult, Severity, FindingCategory, ConfidenceLevel
    from venruk.policy.engine import PolicyEngine, PolicyVerdict

    finding = Finding(
        id="f1",
        title="SQLi",
        description="test",
        severity=Severity.CRITICAL,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="main.py", start_line=1, end_line=1, snippet=""),
        rule_id="SAST-001",
        scanner="sast",
    )
    result = ScanResult(project_name="test", findings=[finding])
    evals = PolicyEngine().evaluate_scan(result)
    assert any(e.verdict == PolicyVerdict.BLOCK for e in evals)


def test_copilot_mock_provider_no_hallucination_without_evidence():
    from venruk.copilot.context.builder import ContextBuilder
    from venruk.copilot.kernel import CopilotKernel
    from venruk.copilot.prompt.assembler import PromptAssembler
    from venruk.copilot.providers.mock import MockProvider

    kernel = CopilotKernel(
        context_builder=ContextBuilder(),
        prompt_assembler=PromptAssembler(),
        provider=MockProvider(),
    )
    resp = kernel.ask("What is our auth architecture?")
    assert resp.has_evidence is False
    assert "don't have evidence" in resp.answer.lower()


def test_signed_intelligence_bundle():
    from venruk.trust.signing import sign_bundle

    bundle = sign_bundle("scan-1", {"findings": 3})
    assert bundle.scan_id == "scan-1"
    assert bundle.signature
