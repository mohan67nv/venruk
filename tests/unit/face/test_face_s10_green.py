"""Face S10 — UX polish, 30-second benchmark, keyboard shortcuts, quality gates."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import StaticModeComposition, WorkspaceContext
from venruk.projections.batch_workflow import BATCH_WORKFLOW_ORDER
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.projections.face_modes import list_face_modes
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace

REPO_ROOT = Path(__file__).resolve().parents[3]
WEB_ROOT = REPO_ROOT / "src/venruk/dashboard/web"

ENGINEERING_HERO_IDS = frozenset(
    {
        "engineering-brief",
        "decision-queue",
        "risk-delta",
        "technical-debt",
        "indicator-strip",
        "recommendation-list",
    }
)

PERSONA_MODES = (
    ("developer", "engineering", "developer"),
    ("engineering_manager", "trends", "lead"),
    ("security_engineer", "security", "developer"),
    ("cto", "executive", "executive"),
    ("platform_operator", "platform", "lead"),
    ("delivery_lead", "workflow", "lead"),
)


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def actionable_repo(tmp_path):
    root = tmp_path / "actionable"
    root.mkdir()
    (root / "app.py").write_text("eval(user_input)\n")
    (root / "pyproject.toml").write_text('[project]\nname = "actionable"\nversion = "0.1.0"\n')
    return root


def test_keyboard_shortcuts_spec_documents_command_palette() -> None:
    spec = (WEB_ROOT / "src/lib/keyboard-shortcuts.ts").read_text(encoding="utf-8")
    assert "⌘K / Ctrl+K" in spec
    assert "g then e" in spec
    assert "g then w" in spec
    assert "Workflow mode" in spec
    assert len(spec.split("SHORTCUT_HELP_ROWS")) >= 2


def test_command_palette_and_help_components_exist() -> None:
    assert (WEB_ROOT / "src/components/CommandPalette.tsx").is_file()
    assert (WEB_ROOT / "src/components/ShortcutHelpSheet.tsx").is_file()
    assert (WEB_ROOT / "src/components/ScanConfirmDialog.tsx").is_file()
    assert (WEB_ROOT / "src/vds/components/FreshnessBadge.tsx").is_file()


def test_sprint5_v1_view_routes_in_frontend() -> None:
    """Sprint 5 — React shell wired to /v1/api/workspace/view/* (G-P0-06)."""
    bff = (WEB_ROOT / "src/lib/bff-fetch.ts").read_text(encoding="utf-8")
    assert "/v1/api/workspace/view/engineering" in bff
    assert "v1Headers" in bff
    assert (WEB_ROOT / "src/lib/v1-api.ts").is_file()
    assert (WEB_ROOT / "src/lib/hooks/useWorkspaceSse.ts").is_file()


def test_time_aware_kicker_covers_dayparts() -> None:
    kicker = (WEB_ROOT / "src/lib/time-aware-kicker.ts").read_text(encoding="utf-8")
    for label in ("Morning brief", "Afternoon brief", "Evening brief", "Night brief"):
        assert label in kicker
    assert "parseBriefReferenceTime" in kicker
    assert "last_scan_at" not in kicker  # scan time applied in widget layer


def test_engineering_brief_is_narrative_not_status_line(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    brief = next(w for w in view.widgets if w.id == "engineering-brief")
    headline = str(brief.data.get("headline", ""))
    assert any(
        headline.lower().startswith(prefix)
        for prefix in (
            "this morning",
            "this afternoon",
            "this evening",
            "tonight",
            "release readiness",
            "actionable",
        )
    )
    assert "open findings across the repository" not in headline.lower()
    assert brief.data.get("next_action")
    assert brief.data.get("last_scan_at")
    assert len(str(brief.data.get("narrative", "")).split()) >= 12


def test_thirty_second_benchmark_fields_on_engineering_hero(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id="engineering", workspace=ws, intelligence=intel, density=Density.STANDARD)
    selected = StaticModeComposition().compose(ctx)
    ids = {w.id for w in selected}
    assert ENGINEERING_HERO_IDS.issubset(ids)

    brief = next(w for w in selected if w.id == "engineering-brief")
    queue = next(w for w in selected if w.id == "decision-queue")
    strip = next(w for w in selected if w.id == "indicator-strip")
    assert brief.data.get("next_action")
    assert brief.data.get("metrics_top")
    assert brief.data.get("metrics_action")
    assert queue.data.get("decisions") or queue.data.get("items")
    assert strip.data.get("indicators")


def test_workflow_mode_process_health_widgets(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.WORKFLOW)
    assert [w.id for w in view.widgets] == [
        "workflow-efficiency",
        "reviewer-load",
        "pipeline-health",
        "lead-time",
        "mttr",
        "timeline",
        "milestone-progress",
    ]
    assert len(view.widgets) == len(BATCH_WORKFLOW_ORDER)


def test_all_ten_face_modes_routable(actionable_repo) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    service = FaceService()
    assert len(list_face_modes()) == 10
    for mode in list_face_modes():
        rendered = service.render_view(
            ws,
            mode.view_kind,
            intelligence=intel,
            density=Density.STANDARD,
            use_cache=False,
        )
        assert rendered["kind"] == mode.view_kind
        assert rendered.get("widgets"), f"{mode.mode_id} returned no widgets"


@pytest.mark.parametrize(("persona", "mode_id", "profile"), PERSONA_MODES)
def test_persona_default_mode_renders(actionable_repo, persona: str, mode_id: str, profile: str) -> None:
    ws = create_workspace(actionable_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id=mode_id, workspace=ws, intelligence=intel, density=Density.STANDARD)
    widgets = StaticModeComposition().compose(ctx)
    assert widgets, f"{persona} mode {mode_id} produced no widgets"
    for widget in widgets:
        assert widget.data.get("dto_type"), f"{persona}: missing dto_type on {widget.id}"


def test_meta_endpoint_exposes_data_freshness(actionable_repo) -> None:
    from venruk.dashboard.server import _collect_topbar_meta

    meta = _collect_topbar_meta(actionable_repo)
    freshness = meta.get("data_freshness")
    assert freshness is None or freshness.get("status") in {"fresh", "warn", "stale"}


@pytest.mark.skipif(not (WEB_ROOT / "node_modules/axe-core").exists(), reason="npm deps not installed")
def test_axe_core_engineering_brief_fixture_green() -> None:
    script = REPO_ROOT / "scripts/ci/check-face-a11y.mjs"
    result = subprocess.run(["node", str(script)], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.skipif(not (WEB_ROOT / ".next/app-build-manifest.json").exists(), reason="frontend not built")
def test_face_bundle_budget_green() -> None:
    script = REPO_ROOT / "scripts/ci/check-face-bundle.mjs"
    result = subprocess.run(["node", str(script)], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
