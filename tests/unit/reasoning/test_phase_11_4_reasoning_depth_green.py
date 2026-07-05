"""Phase 11.4 — ReasoningCoordinator.reason produces trace, governance, recommendations."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.reasoning.coordinator import get_reasoning_coordinator, reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_reasoning_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_reasoning_coordinator()


def test_reasoning_coordinator_reason_depth(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\npassword = 'secret'\neval(os.environ['X'])\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    coord = get_reasoning_coordinator()
    result = coord.reason(ws)

    assert result.trace_id
    assert result.strategy_id
    assert isinstance(result.governance_passed, bool)
    assert isinstance(result.recommendations, tuple)

    trace = coord.runtime.last_trace()
    assert trace is not None
    assert trace.trace_id == result.trace_id
    assert trace.governance_passed == result.governance_passed
