"""Face S9 — Decision Intelligence v1, comparative decision queue."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.face_service import FaceService
from venruk.intelligence.decision_intelligence import DecisionIntelligenceEngine
from venruk.projections.builder import ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.engineering_projection import build_engineering_projection
from venruk.projections.models import ViewKind
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace

FIXTURE_ROOT = (
    Path(__file__).resolve().parents[3]
    / "docs/platform_qualification/fixtures/large-python-app"
)


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def actionable_repo(tmp_path):
    """Minimal repo that produces SAST findings and recommendations."""
    root = tmp_path / "actionable"
    root.mkdir()
    (root / "app.py").write_text("eval(user_input)\n")
    (root / "pyproject.toml").write_text('[project]\nname = "actionable"\nversion = "0.1.0"\n')
    return root


def test_decision_option_model_fields() -> None:
    from venruk.intelligence.decision_intelligence.models import DecisionOption

    option = DecisionOption(
        option_id="opt.a",
        label="Option A",
        title="Fix now",
        impact="−1 critical",
        risk="low",
        cost="~2h",
        delay="none",
        confidence=0.9,
        evidence=("finding f1",),
        recommended=True,
    )
    payload = option.to_dict()
    for key in ("impact", "risk", "cost", "delay", "confidence", "evidence"):
        assert key in payload


def test_engineering_projection_includes_decisions_field(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    if not ws.recommendations:
        pytest.skip("fixture produced no recommendations")
    intel = derive_intelligence(ws)
    projection = build_engineering_projection(ws, intel)
    assert "decisions" in projection.to_dict()
    assert isinstance(projection.decisions, tuple)


def test_decision_intelligence_emits_two_options_per_finding(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    if not ws.recommendations:
        pytest.skip("fixture produced no recommendations")
    decisions = DecisionIntelligenceEngine().evaluate(ws)
    assert len(decisions) >= 1
    first = decisions[0]
    assert first.option_count >= 2
    assert first.options[0].recommended is True
    assert first.options[1].recommended is False
    for option in first.options:
        assert option.evidence
        assert option.explainability_id


def test_decision_queue_widget_includes_comparative_decisions(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    if not ws.recommendations:
        pytest.skip("fixture produced no recommendations")
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    queue = next(w for w in view.widgets if w.id == "decision-queue")
    assert queue.data["dto_type"] == "DecisionQueueDTO"
    assert len(queue.data.get("decisions", [])) >= 1
    options = queue.data["decisions"][0]["options"]
    assert len(options) >= 2
    assert options[0]["impact"]
    assert options[0]["cost"]
    assert options[1]["delay"]


def test_face_service_decision_queue_routable(actionable_repo) -> None:
    bundle = FaceService().build(actionable_repo, persist=False)
    if not bundle.workspace.recommendations:
        pytest.skip("fixture produced no recommendations")
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.ENGINEERING,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    queue = next(w for w in view["widgets"] if w.get("id") == "decision-queue")
    assert len(queue.get("decisions", [])) >= 1
    assert len(queue["decisions"][0]["options"]) >= 2


@pytest.mark.skipif(not FIXTURE_ROOT.is_dir(), reason="large-python-app fixture missing")
def test_large_fixture_decisions_have_tradeoffs() -> None:
    ws = create_workspace(FIXTURE_ROOT, persist=False, notify_runtime=False)
    if not ws.recommendations:
        pytest.skip("fixture produced no recommendations")
    decisions = DecisionIntelligenceEngine().evaluate(ws)
    assert decisions
    assert all(d.option_count >= 2 for d in decisions)
