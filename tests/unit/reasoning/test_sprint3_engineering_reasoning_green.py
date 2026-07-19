"""Sprint 3 — Engineering Reasoning Foundation (ENG-0200…0213)."""
from __future__ import annotations

import pytest
from pathlib import Path

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.reasoning.coordinator import get_reasoning_coordinator, reset_reasoning_coordinator
from venruk.reasoning.observability import reset_reasoning_observability
from venruk.reasoning.runtime import ReasoningRuntime
from venruk.reasoning.scenario_engine import ScenarioEngine
from venruk.reasoning.strategy_registry import get_reasoning_strategy_registry, reset_reasoning_strategy_registry
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_reasoning_strategy_registry()
    reset_reasoning_observability()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_reasoning_strategy_registry()
    reset_reasoning_observability()


def test_eng_0201_coordinator_reason_is_canonical_entry(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    coord = get_reasoning_coordinator()
    result = coord.reason(ws)
    assert result.trace_id.startswith("rtrace-")
    assert result.strategy_id == "reasoning.default/1.0"
    assert len(coord.registered_reasoning_ids()) == 13


def test_eng_0213_runtime_executes_strategy_engines(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("password = 'secret'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    runtime = ReasoningRuntime()
    full = runtime.execute(ws, None, strategy="full")
    assert len(full.scenarios) >= 1
    trace = runtime.last_trace()
    assert trace is not None
    assert "scenario" in trace.engines_run


def test_eng_0208_scenario_engine_produces_what_if_path(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "auth.py").write_text("eval(user_input)\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    paths = ScenarioEngine().simulate(ws, None)
    assert len(paths) >= 1
    for path in paths:
        assert path.has_evidence()
        assert path.kind in {"security", "quality"}


def test_platform_core_reason_delegates_to_coordinator(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    core = get_platform_core_coordinator()
    intel = core.derive_intelligence(ws, project_root=root)
    result = core.reason(ws, intel)
    assert result.governance_passed is True
    assert result.version == "reasoning-result/1.0"


def test_intelligence_decision_duplicate_deprecated_reexport() -> None:
    import importlib
    import sys

    for key in list(sys.modules):
        if key.startswith("venruk.intelligence.decision_intelligence"):
            del sys.modules[key]
    with pytest.warns(DeprecationWarning):
        mod = importlib.import_module("venruk.intelligence.decision_intelligence")
    from venruk.reasoning.comparative_decision import DecisionIntelligenceEngine as Authority

    assert mod.DecisionIntelligenceEngine is Authority


def test_intelligence_prediction_deprecated_reexport() -> None:
    import importlib
    import sys

    if "venruk.intelligence.prediction" in sys.modules:
        del sys.modules["venruk.intelligence.prediction"]
    with pytest.warns(DeprecationWarning):
        mod = importlib.import_module("venruk.intelligence.prediction")
    from venruk.reasoning.prediction_models import PredictionIntelligence as Authority

    assert mod.PredictionIntelligence is Authority


def test_face_bundle_includes_reasoning(tmp_path: Path) -> None:
    from venruk.app.face_service import FaceService

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    bundle = FaceService().build(root, persist=False)
    assert bundle.reasoning.trace_id.startswith("rtrace-")


def test_strategy_registry_lists_builtin_strategies() -> None:
    registry = get_reasoning_strategy_registry()
    strategies = registry.list_strategies()
    ids = {s.strategy_id for s in strategies}
    assert "reasoning.default/1.0" in ids
    assert "reasoning.full/1.0" in ids
