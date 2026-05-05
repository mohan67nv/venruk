"""E2E integration — Sprint P5-3 specialist pipeline validation."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.specialists.bridge import merge_copilot_evidence
from venruk.specialists.models import SpecialistAnalysisPayload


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


def test_e2e_scan_to_specialist_recommendations(vuln_repo: Path) -> None:
    """Scanner → Rule Pack → Specialist → Recommendation."""
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    assert scan.findings

    start = time.perf_counter()
    result = SpecialistAnalysisPipeline().run(
        scan, repo_id=vuln_repo.name, root_path=str(vuln_repo)
    )
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 2000, f"Specialist pipeline {elapsed_ms:.0f}ms exceeds 2s budget"

    payload = result.payload
    assert isinstance(payload, SpecialistAnalysisPayload)
    assert payload.recommendation_count >= 1
    assert "specialist.security" in payload.specialists_invoked

    rec = payload.recommendations[0]
    assert rec.evidence.remediation
    assert rec.evidence.impact
    assert rec.confidence > 0


def test_e2e_orchestrator_includes_specialist_step(vuln_repo: Path) -> None:
    """Full orchestrator run includes specialist analysis step."""
    orch = IntelligenceRuntimeOrchestrator(vuln_repo)
    run = orch.run(scan=True, persist=False)
    steps = {d.step for d in run.diagnostics}
    assert "specialist" in steps
    assert run.specialist_result is not None
    assert run.specialist_result.payload.recommendation_count >= 1


def test_e2e_copilot_grounding_from_specialist(vuln_repo: Path) -> None:
    """Specialist results ground Copilot evidence without modifying Gen4."""
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))

    gen1_mock = type("PR", (), {"scan_id": scan.scan_id, "finding_count": len(scan.findings)})()
    citations = merge_copilot_evidence(gen1_mock, spec, "fix eval", "recommendation")
    assert len(citations) >= 2
