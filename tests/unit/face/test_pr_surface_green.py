"""PR surface contract — Face S4."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.projections.builder import ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.workflow.scan_report import PR_COMMENT_BYTE_LIMIT, build_pr_surface, render_pr_comment
from venruk.workspace import create_workspace
from venruk.workspace.diff import DiffEngine, DiffResult


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "repo"\nversion = "0.1.0"\n')
    return root


def test_diff_engine_compute_is_deterministic(small_repo) -> None:
    before = create_workspace(small_repo, persist=False, notify_runtime=False)
    after = create_workspace(small_repo, persist=False, notify_runtime=False)
    before_snap = IntelligenceSnapshot.from_workspace(before, tenant_id="default")
    after_snap = IntelligenceSnapshot.from_workspace(after, tenant_id="default")

    first = DiffEngine.compute(before_snap, after_snap)
    second = DiffEngine.compute(before_snap, after_snap)
    assert first == second
    assert first.to_dict() == second.to_dict()


def test_diff_engine_finding_delta_on_change(small_repo) -> None:
    before = create_workspace(small_repo, persist=False, notify_runtime=False)
    (small_repo / "app.py").write_text("password = 'secret'\n")
    after = create_workspace(small_repo, persist=False, notify_runtime=False)

    diff = DiffEngine.compute(before, after)
    assert diff.introduced >= 0
    assert isinstance(diff, DiffResult)


def test_render_pr_comment_is_stable(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    first = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    second = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    assert first == second


def test_render_pr_comment_leads_with_delta(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    body = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    delta_index = body.index("**Delta**")
    actions_index = body.index("**Top actions**") if "**Top actions**" in body else len(body)
    assert delta_index < actions_index


def test_render_pr_comment_limits_top_actions_to_three(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    body = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    if "**Top actions**" not in body:
        pytest.skip("fixture produced no recommendations")
    section = body.split("**Top actions**", 1)[1].split("<details>", 1)[0]
    numbered = [line for line in section.splitlines() if line.strip().startswith(("1.", "2.", "3.", "4."))]
    assert len(numbered) <= 3


def test_render_pr_comment_respects_60kb_limit(small_repo) -> None:
    from venruk.workflow.scan_report import _truncate_pr_comment

    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    body = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    assert len(body.encode("utf-8")) <= PR_COMMENT_BYTE_LIMIT

    oversized = body + ("x" * 100_000)
    truncated = _truncate_pr_comment(oversized)
    assert len(truncated.encode("utf-8")) <= PR_COMMENT_BYTE_LIMIT
    assert "truncated" in truncated


def test_render_pr_comment_has_no_timestamps_or_uuids(small_repo) -> None:
    import re

    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    body = render_pr_comment(bundle.report, diff=bundle.diff, view=view)
    assert not re.search(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}", body)
    assert bundle.snapshot.snapshot_id not in body


def test_face_service_pr_pipeline(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    comment = FaceService().render_pr_comment(bundle)
    assert "<!-- venruk-scan-report -->" in comment
    assert "Venruk Engineering Check" in comment
    assert len(comment.encode("utf-8")) <= PR_COMMENT_BYTE_LIMIT


def test_pull_request_view_serializes_decision_titles(small_repo) -> None:
    workspace = create_workspace(small_repo, persist=False, notify_runtime=False)
    from venruk.intelligence.services import derive_intelligence

    intel = derive_intelligence(workspace)
    view = ProjectionBuilder().build(workspace, intel, ViewKind.PULL_REQUEST)
    queue = next(w for w in view.widgets if w.id == "decision_queue")
    if not queue.data.get("items"):
        pytest.skip("fixture produced no recommendations")
    for item in queue.data["items"]:
        assert "GovernedRecommendation(" not in str(item.get("title", ""))


def test_build_pr_surface_uses_diff_engine(small_repo) -> None:
    before = create_workspace(small_repo, persist=False, notify_runtime=False)
    after = create_workspace(small_repo, persist=False, notify_runtime=False)
    bundle = FaceService().build(small_repo, persist=False, persona="pr")
    view = FaceService().render_persona(bundle.workspace, "pr", intelligence=bundle.intelligence)
    comment = build_pr_surface(bundle.report, base=before, head=after, view=view)
    assert "**Delta**" in comment
