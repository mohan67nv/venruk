"""P5-5 performance validation — developer workflow platform."""
from __future__ import annotations

import json
import time

import pytest

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.governance import GovernancePipeline
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.workflow import (
    RenderTarget,
    create_review,
    export_sarif,
    get_renderer_registry,
    render_review,
    reset_renderer_registry,
)


@pytest.fixture(autouse=True)
def _clean() -> None:
    reset_renderer_registry()
    yield
    reset_renderer_registry()


@pytest.fixture
def medium_repo(tmp_path):
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(40):
        (root / f"mod_{i:03d}.py").write_text(f"password = 'p{i}'\neval(str({i}))\n")
    (root / "pyproject.toml").write_text('[project]\nname = "medium"\nversion = "0.1.0"\n')
    return root


def _review_for(root):
    scan = ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="medium", root_path=str(root))
    gov = GovernancePipeline().run(spec)
    return create_review(scan, gov)


@pytest.mark.phase5_sla
def test_review_generation_under_500ms(medium_repo) -> None:
    scan = ScanService(root_path=medium_repo).scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(
        scan, repo_id="medium", root_path=str(medium_repo)
    )
    gov = GovernancePipeline().run(spec)
    start = time.perf_counter()
    create_review(scan, gov)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 500, f"Review generation {ms:.1f}ms exceeds 500ms budget"


@pytest.mark.phase5_sla
def test_renderer_latency_under_200ms(medium_repo) -> None:
    review = _review_for(medium_repo)
    reg = get_renderer_registry()
    for target in (RenderTarget.MARKDOWN, RenderTarget.CLI, RenderTarget.JSON):
        start = time.perf_counter()
        reg.render(review, target)
        ms = (time.perf_counter() - start) * 1000
        assert ms < 200, f"{target.value} render {ms:.1f}ms exceeds 200ms budget"


@pytest.mark.phase5_sla
def test_sarif_export_under_300ms(medium_repo) -> None:
    review = _review_for(medium_repo)
    start = time.perf_counter()
    sarif = export_sarif(review)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 300, f"SARIF export {ms:.1f}ms exceeds 300ms budget"
    json.loads(sarif)


@pytest.mark.phase5_sla
def test_github_payload_under_200ms(medium_repo) -> None:
    review = _review_for(medium_repo)
    start = time.perf_counter()
    render_review(review, RenderTarget.GITHUB_PR)
    render_review(review, RenderTarget.GITHUB_CHECK, head_sha="abc")
    ms = (time.perf_counter() - start) * 1000
    assert ms < 200, f"GitHub payload {ms:.1f}ms exceeds 200ms budget"
