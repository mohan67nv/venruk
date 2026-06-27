"""E2E integration — Sprint P5-4 governance pipeline."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.governance import GovernancePipeline
from venruk.governance.bridge import merge_governance_copilot_evidence
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.specialists import SpecialistAnalysisPipeline


@pytest.fixture
def vuln_repo(tmp_path: Path) -> Path:
    root = tmp_path / "vuln"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\nresult = eval(user_input)\n")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "vuln-demo"\nversion = "0.1.0"\n'
        'dependencies = ["requests>=2.28.0"]\n'
    )
    return root


@pytest.fixture
def medium_repo(tmp_path: Path) -> Path:
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(40):
        (root / f"mod_{i:03d}.py").write_text(
            f"password = 'p{i}'\nresult = eval(str({i}))\n"
        )
    (root / "pyproject.toml").write_text(
        '[project]\nname = "medium-demo"\nversion = "0.1.0"\n'
        'dependencies = ["requests>=2.28.0"]\n'
    )
    return root


def test_e2e_scan_specialist_governance(vuln_repo: Path) -> None:
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    assert scan.findings

    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))
    start = time.perf_counter()
    gov = GovernancePipeline().run(spec)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 3000, f"Governance pipeline {ms:.0f}ms exceeds 3s budget"

    payload = gov.payload
    assert isinstance(payload, GovernanceAnalysisPayload)
    assert payload.recommendation_count >= 1
    gov_rec = payload.recommendations[0]
    assert gov_rec.policy_results
    assert gov_rec.governance.reasoning
    assert gov_rec.recommendation.evidence.remediation


def test_e2e_orchestrator_governance_step(vuln_repo: Path) -> None:
    orch = IntelligenceRuntimeOrchestrator(vuln_repo)
    run = orch.run(scan=True, persist=False)
    steps = {d.step for d in run.diagnostics}
    assert "specialist" in steps
    assert "governance" in steps
    assert run.governance_result is not None
    assert run.governance_result.payload.recommendation_count >= 1


def test_e2e_medium_repo_governance_performance(medium_repo: Path) -> None:
    service = ScanService(root_path=medium_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="medium", root_path=str(medium_repo))
    start = time.perf_counter()
    gov = GovernancePipeline().run(spec)
    duration_s = time.perf_counter() - start
    assert duration_s < 5.0
    assert gov.payload.recommendation_count >= 1


def test_e2e_copilot_governance_grounding(vuln_repo: Path) -> None:
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))
    gov = GovernancePipeline().run(spec)
    gen1_mock = type("PR", (), {"scan_id": scan.scan_id})()
    cites = merge_governance_copilot_evidence(gen1_mock, gov, "policy eval", "recommendation")
    assert len(cites) >= 2
