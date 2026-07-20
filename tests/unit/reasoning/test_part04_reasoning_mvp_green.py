"""Part 04 Reasoning — MVP completeness: all 13 capabilities bound, no deprecated-path leak."""
from __future__ import annotations

import warnings
from pathlib import Path

import pytest

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.reasoning.coordinator import get_reasoning_coordinator, reset_reasoning_coordinator
from venruk.workspace import create_workspace

_REASONING_IDS = (
    "ENG-0200", "ENG-0201", "ENG-0202", "ENG-0204", "ENG-0205",
    "ENG-0206", "ENG-0207", "ENG-0208", "ENG-0209", "ENG-0210",
    "ENG-0211", "ENG-0212", "ENG-0213",
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()


def test_all_reasoning_capabilities_bound_to_real_modules() -> None:
    coord = get_reasoning_coordinator()
    registry = coord.core_coordinator.capability_registry
    for eng_id in _REASONING_IDS:
        rec = registry.get(eng_id)
        assert rec.module.startswith("venruk.reasoning"), f"{eng_id} → {rec.module}"
        assert rec.status in {"partial", "implemented"}


def test_reasoning_result_no_deprecated_intelligence_import() -> None:
    """reasoning/result.py must not pull the deprecated decision_intelligence package."""
    import inspect

    import venruk.reasoning.result as result_mod

    source = Path(inspect.getsourcefile(result_mod)).read_text(encoding="utf-8")
    assert "intelligence.decision_intelligence" not in source


def test_canonical_decision_models_have_no_intelligence_dependency() -> None:
    import inspect

    import venruk.reasoning.decision_models as dm

    source = Path(inspect.getsourcefile(dm)).read_text(encoding="utf-8")
    import_lines = [
        line for line in source.splitlines()
        if line.strip().startswith(("import ", "from "))
    ]
    assert not any("venruk.intelligence" in line for line in import_lines)


def test_reason_produces_trace_without_deprecation_warning(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(input())\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    core = get_platform_core_coordinator()
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        # Importing/using reasoning path must not raise a DeprecationWarning
        from venruk.reasoning.decision_models import ComparativeDecision  # noqa: F401

        result = core.reason(ws)
    assert result.trace_id.startswith("rtrace-")


def test_backcompat_models_reexport_still_works() -> None:
    from venruk.reasoning.decision_models import ComparativeDecision as Canonical
    import warnings as _w

    with _w.catch_warnings():
        _w.simplefilter("ignore", DeprecationWarning)
        from venruk.intelligence.decision_intelligence.models import ComparativeDecision as Legacy

    assert Legacy is Canonical
