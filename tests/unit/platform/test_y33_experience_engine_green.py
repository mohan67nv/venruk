"""Y33 — ExperienceEngine · PersonalizationEngine · AdaptiveCompositionEngine · VDS badges."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.platform.intent import UserIntentClassifier, UserIntent
from venruk.platform.personalization import PersonalizationEngine
from venruk.platform.composition import (
    AdaptiveCompositionEngine,
    ExperienceEngine,
    StaticModeComposition,
    WorkspaceContext,
    MODE_TO_VIEW_KIND,
)
from venruk.projections.models import WidgetDTO, WidgetType
from venruk.projections.builder import Density


# ── ExperienceCoordinator + Layout (Sprint 4) ─────────────────────────────────

def test_experience_coordinator_exports_from_package() -> None:
    from venruk.experience import ExperienceCoordinator, LayoutEngine, experience_search

    assert ExperienceCoordinator.ENG_ID == "ENG-0300"
    assert LayoutEngine is not None
    assert callable(experience_search)


# ── Intent Classifier ─────────────────────────────────────────────────────────

def test_intent_classifier_triage_from_query() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="I need to fix the critical issues now")
    assert intent.kind == "triage"
    assert intent.confidence == "high"
    assert "decision-queue" in intent.widget_boost


def test_intent_classifier_plan_from_query() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="plan our sprint priorities for next week")
    assert intent.kind == "plan"


def test_intent_classifier_report_from_query() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="generate an executive report for the board")
    assert intent.kind == "report"
    assert "executive" in intent.preferred_modes


def test_intent_classifier_falls_back_to_mode_default() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="", current_mode="security")
    assert intent.kind == "investigate"
    assert intent.confidence == "medium"


def test_intent_classifier_unknown_for_blank_unknown_mode() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="", current_mode="nonexistent")
    assert intent.kind == "unknown"
    assert intent.confidence == "low"


def test_intent_to_dict_round_trip() -> None:
    clf = UserIntentClassifier()
    intent = clf.classify(query="monitor live changes", current_mode="fleet")
    d = intent.to_dict()
    assert d["kind"] == "monitor"
    assert isinstance(d["widget_boost"], list)
    assert isinstance(d["preferred_modes"], list)


# ── PersonalizationEngine ─────────────────────────────────────────────────────

def test_personalization_pin_and_get(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    prefs = engine.pin_widget("alice", "decision-queue")
    assert "decision-queue" in prefs.pinned_widgets
    loaded = engine.get("alice")
    assert "decision-queue" in loaded.pinned_widgets


def test_personalization_dismiss_and_undismiss(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    engine.dismiss_widget("alice", "benchmark_score")
    prefs = engine.get("alice")
    assert "benchmark_score" in prefs.dismissed_widgets
    engine.undismiss_widget("alice", "benchmark_score")
    prefs2 = engine.get("alice")
    assert "benchmark_score" not in prefs2.dismissed_widgets


def test_personalization_pin_removes_from_dismissed(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    engine.dismiss_widget("alice", "hotspot")
    engine.pin_widget("alice", "hotspot")
    prefs = engine.get("alice")
    assert "hotspot" in prefs.pinned_widgets
    assert "hotspot" not in prefs.dismissed_widgets


def test_personalization_actor_hash_privacy(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    engine.pin_widget("alice@company.com", "risk-delta")
    data = (tmp_path / ".venruk" / "store" / "personalization.jsonl").read_text()
    assert "alice@company.com" not in data


def test_personalization_reset(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    engine.pin_widget("bob", "indicator-strip")
    engine.reset("bob")
    prefs = engine.get("bob")
    assert prefs.pinned_widgets == []


def test_personalization_preferred_mode_and_density(tmp_path: Path) -> None:
    engine = PersonalizationEngine(tmp_path)
    engine.set_preferred_mode("charlie", "security")
    engine.set_preferred_density("charlie", "forensic")
    prefs = engine.get("charlie")
    assert prefs.preferred_mode == "security"
    assert prefs.preferred_density == "forensic"


# ── ExperienceEngine ──────────────────────────────────────────────────────────

def _make_widgets(ids: list[str]) -> list[WidgetDTO]:
    return [WidgetDTO(type=WidgetType.SUMMARY, id=w, data={}) for w in ids]


def test_experience_engine_pinned_to_top() -> None:
    engine = ExperienceEngine()
    base = _make_widgets(["a", "b", "c", "d"])
    result = engine.apply(base, context=None, pinned=["c"])  # type: ignore[arg-type]
    assert result[0].id == "c"
    assert result[0].pinned is True


def test_experience_engine_boost_reorders_after_pinned() -> None:
    engine = ExperienceEngine()
    base = _make_widgets(["a", "b", "c", "d"])
    result = engine.apply(base, context=None, intent_boost=["d", "b"])
    ids = [w.id for w in result]
    assert ids.index("d") < ids.index("a")
    assert ids.index("b") < ids.index("a")
    assert ids.index("d") < ids.index("b")   # boost order preserved


def test_experience_engine_dismissed_removed() -> None:
    engine = ExperienceEngine()
    base = _make_widgets(["a", "b", "c"])
    result = engine.apply(base, context=None, dismissed=["b"])
    ids = [w.id for w in result]
    assert "b" not in ids


def test_experience_engine_preserves_all_non_dismissed() -> None:
    engine = ExperienceEngine()
    base = _make_widgets(["a", "b", "c", "d"])
    result = engine.apply(base, context=None, dismissed=["c"])
    assert len(result) == 3
    assert {w.id for w in result} == {"a", "b", "d"}


# ── VDS Badges on WidgetDTO ───────────────────────────────────────────────────

def test_widget_dto_trust_badge_serialized() -> None:
    w = WidgetDTO(
        type=WidgetType.SUMMARY,
        id="engineering-brief",
        data={"text": "ok"},
        trust_badge="ai_generated_reviewed",
        evidence_badge="high",
    )
    d = w.to_dict()
    assert d["trust_badge"] == "ai_generated_reviewed"
    assert d["evidence_badge"] == "high"


def test_widget_dto_no_badge_by_default() -> None:
    w = WidgetDTO(type=WidgetType.KPI, id="cto_score", data={})
    d = w.to_dict()
    assert "trust_badge" not in d
    assert "evidence_badge" not in d
    assert "pinned" not in d


def test_widget_dto_pinned_flag_serialized() -> None:
    w = WidgetDTO(type=WidgetType.KPI, id="indicator-strip", data={}, pinned=True)
    assert w.to_dict()["pinned"] is True


# ── AdaptiveCompositionEngine integration ────────────────────────────────────

from venruk.workspace import create_workspace


def test_adaptive_composition_with_experience_reorders(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    from venruk.intelligence.services.bundle import derive_intelligence
    intel = derive_intelligence(ws)

    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=Density.STANDARD,
    )

    engine = AdaptiveCompositionEngine()
    exp = ExperienceEngine()
    engine.with_experience(exp)

    # Baseline from static
    static = StaticModeComposition()
    base_ids = [w.id for w in static.compose(ctx)]

    # Adaptive with triage intent boosts decision-queue to the top
    clf = UserIntentClassifier()
    intent = clf.classify(query="fix critical issues", current_mode="engineering")
    adapted = engine._experience.apply(
        static.compose(ctx),
        ctx,
        intent_boost=intent.widget_boost,
    )

    adapted_ids = [w.id for w in adapted]
    assert set(adapted_ids) == set(base_ids)  # same widgets, different order
    # decision-queue should come before widgets not in boost list
    boost_set = set(intent.widget_boost)
    first_non_boosted = next((i for i, w in enumerate(adapted) if w.id not in boost_set), len(adapted))
    first_boosted = next((i for i, w in enumerate(adapted) if w.id in boost_set), len(adapted))
    assert first_boosted <= first_non_boosted


def test_y33_gate_intent_changes_widget_order(tmp_path: Path) -> None:
    """Gate: triage intent produces different widget order than monitor intent."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("# app\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    from venruk.intelligence.services.bundle import derive_intelligence
    intel = derive_intelligence(ws)

    ctx = WorkspaceContext(
        mode_id="engineering",
        workspace=ws,
        intelligence=intel,
        density=Density.STANDARD,
    )

    clf = UserIntentClassifier()
    static = StaticModeComposition()
    exp = ExperienceEngine()
    base = static.compose(ctx)

    triage_intent = clf.classify(query="fix critical issues now", current_mode="engineering")
    monitor_intent = clf.classify(query="monitor live status", current_mode="engineering")

    triage_order = [w.id for w in exp.apply(base, ctx, intent_boost=triage_intent.widget_boost)]
    monitor_order = [w.id for w in exp.apply(base, ctx, intent_boost=monitor_intent.widget_boost)]

    assert triage_order != monitor_order, "Different intents must produce different widget order"
