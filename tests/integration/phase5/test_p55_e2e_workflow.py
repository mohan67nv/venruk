"""E2E integration — Sprint P5-5 developer workflow platform."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.governance import GovernancePipeline
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.workflow import (
    RenderTarget,
    create_review,
    export_json,
    export_markdown,
    export_sarif,
    render_review,
)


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


def test_e2e_full_pipeline_to_review(vuln_repo: Path) -> None:
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))
    gov = GovernancePipeline().run(spec)

    start = time.perf_counter()
    review = create_review(scan, gov)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 500, f"Review generation {ms:.0f}ms exceeds 500ms budget"

    assert review.recommendations
    assert review.suggested_fixes
    assert review.content_hash
    md = export_markdown(review)
    assert review.review_id in md
    sarif = json.loads(export_sarif(review))
    assert sarif["runs"]


def test_e2e_renderer_consistency(vuln_repo: Path) -> None:
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))
    gov = GovernancePipeline().run(spec)
    review = create_review(scan, gov)

    targets = (
        RenderTarget.MARKDOWN,
        RenderTarget.CLI,
        RenderTarget.JSON,
        RenderTarget.REST,
        RenderTarget.GITHUB_PR,
        RenderTarget.GITHUB_CHECK,
        RenderTarget.GITLAB_MR,
        RenderTarget.DASHBOARD,
        RenderTarget.IDE,
        RenderTarget.SARIF,
    )
    for target in targets:
        out = render_review(review, target, head_sha="deadbeef")
        assert out is not None

    js = json.loads(export_json(review))
    assert js["content_hash"] == review.content_hash


def test_e2e_orchestrator_review_step(vuln_repo: Path) -> None:
    orch = IntelligenceRuntimeOrchestrator(vuln_repo)
    run = orch.run(scan=True, persist=False)
    steps = {d.step for d in run.diagnostics}
    assert "review" in steps
    assert run.review_result is not None
    assert run.review_result.recommendations


def test_e2e_medium_repo_review(medium_repo: Path) -> None:
    service = ScanService(root_path=medium_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(
        scan, repo_id="medium", root_path=str(medium_repo)
    )
    gov = GovernancePipeline().run(spec)
    start = time.perf_counter()
    review = create_review(scan, gov)
    duration_s = time.perf_counter() - start
    assert duration_s < 2.0
    assert review.recommendations
    sarif = export_sarif(review)
    assert "venruk" in sarif.lower() or "runs" in sarif


def test_trust_propagation(vuln_repo: Path) -> None:
    service = ScanService(root_path=vuln_repo)
    scan = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(vuln_repo))
    gov = GovernancePipeline().run(spec)
    review = create_review(scan, gov)

    assert review.platform_version.platform_api_version
    assert review.provenance.engine_name
    assert review.confidence.source
    assert review.lifecycle
    assert review.scope
    assert review.content_hash.startswith("review-content.")

    rest = render_review(review, RenderTarget.REST)
    assert rest["review"]["content_hash"] == review.content_hash
