"""Unit tests — workflow foundation (P5-5)."""
from __future__ import annotations

import json

import pytest

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.governance import GovernancePipeline
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.workflow import (
    RenderTarget,
    ReviewEngine,
    create_review,
    export_json,
    export_markdown,
    export_sarif,
    get_renderer_registry,
    render_review,
    reset_renderer_registry,
)
from venruk.workflow.publish.github import GitHubReviewPublisher


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    reset_renderer_registry()
    yield
    reset_renderer_registry()


@pytest.fixture
def vuln_repo(tmp_path):
    root = tmp_path / "vuln"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\nresult = eval(user_input)\n")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "vuln-demo"\nversion = "0.1.0"\n'
    )
    return root


def _pipeline_review(root):
    scan = ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=False)
    spec = SpecialistAnalysisPipeline().run(scan, repo_id="demo", root_path=str(root))
    gov = GovernancePipeline().run(spec)
    return create_review(scan, gov), scan, gov


def test_review_engine_aggregates_governed_intelligence(vuln_repo) -> None:
    review, scan, gov = _pipeline_review(vuln_repo)
    assert review.scan_id == scan.scan_id
    assert review.findings
    assert review.recommendations
    assert review.policy_results
    assert review.evidence
    assert review.content_hash
    assert review.platform_version.platform_api_version == "workflow/1.0"
    assert review.provenance.engine_name == "workflow-review"
    assert review.confidence.score > 0


def test_suggested_fixes_linked_to_recommendations(vuln_repo) -> None:
    review, _, _ = _pipeline_review(vuln_repo)
    assert review.suggested_fixes
    fix = review.suggested_fixes[0]
    assert fix.recommendation_id
    assert fix.finding_id
    assert fix.deterministic is True
    assert fix.affected_files


def test_renderer_registry_covers_all_targets() -> None:
    reg = get_renderer_registry()
    for target in RenderTarget:
        reg.get(target)


def test_renderer_consistency_across_targets(vuln_repo) -> None:
    review, _, _ = _pipeline_review(vuln_repo)
    md = render_review(review, RenderTarget.MARKDOWN)
    cli = render_review(review, RenderTarget.CLI)
    assert review.review_id in md
    assert review.repo_id in cli
    dashboard = render_review(review, RenderTarget.DASHBOARD)
    assert dashboard["review_id"] == review.review_id
    assert dashboard["trust"]["content_hash"] == review.content_hash


def test_export_apis(vuln_repo) -> None:
    review, _, _ = _pipeline_review(vuln_repo)
    md = export_markdown(review)
    assert "# Venruk Review" in md
    js = export_json(review)
    data = json.loads(js)
    assert data["review_id"] == review.review_id
    sarif = export_sarif(review)
    doc = json.loads(sarif)
    assert doc["$schema"]
    assert doc["runs"]


def test_github_renderers(vuln_repo) -> None:
    review, _, _ = _pipeline_review(vuln_repo)
    pr_body = render_review(review, RenderTarget.GITHUB_PR)
    assert "<!-- venruk-review -->" in pr_body
    check = render_review(review, RenderTarget.GITHUB_CHECK, head_sha="abc123")
    assert check["conclusion"] in ("success", "neutral", "failure")
    assert check["head_sha"] == "abc123"


def test_github_merge_status(vuln_repo) -> None:
    review, _, _ = _pipeline_review(vuln_repo)
    status = GitHubReviewPublisher().merge_status(review)
    assert "merge_allowed" in status
    assert status["review_id"] == review.review_id


def test_review_engine_does_not_scan(vuln_repo) -> None:
    """ReviewEngine only aggregates — no scanner imports."""
    import inspect

    src = inspect.getsource(ReviewEngine)
    assert "ScanService" not in src
    assert "SpecialistAnalysisPipeline" not in src
    assert "GovernancePipeline" not in src
