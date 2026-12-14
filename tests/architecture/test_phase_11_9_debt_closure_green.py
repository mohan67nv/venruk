"""Phase 11.9 — architecture debt closure."""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from venruk.reasoning.graph import build_reasoning_graph_context
from venruk.reasoning.reasoning_graph import build_reasoning_graph
from venruk.workspace import create_workspace

_GRAPH_SOURCE = Path(__file__).resolve().parents[2] / "src" / "venruk" / "reasoning" / "graph.py"


def test_policy_shim_import_raises() -> None:
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("venruk.policy")


def test_fix_namespace_removed() -> None:
    with pytest.raises(ModuleNotFoundError, match=r"No module named 'venruk\.fix'"):
        importlib.import_module("venruk.fix")


def test_intelligence_decision_intelligence_shim_removed() -> None:
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("venruk.intelligence.decision_intelligence")


def test_reasoning_graph_module_has_no_intelligence_import() -> None:
    source = _GRAPH_SOURCE.read_text(encoding="utf-8")
    assert "venruk.intelligence" not in source


def test_build_reasoning_graph_uses_graph_data_param(tmp_path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    graph_data = {
        "query": "security hotspots",
        "node_count": 3,
        "edge_count": 2,
        "nodes": [
            {"id": "f-1", "node_type": "vulnerability"},
            {"id": "src/app.py", "node_type": "file"},
        ],
    }
    ctx = build_reasoning_graph(ws, graph_data=graph_data)
    assert ctx.node_count == 3
    assert ctx.edge_count == 2
    assert ctx.related_findings == ("f-1",)
    assert "src/app.py" in ctx.hotspot_nodes


def test_build_reasoning_graph_context_empty_when_no_data() -> None:
    ctx = build_reasoning_graph_context(None)
    assert ctx.node_count == 0
    assert ctx.related_findings == ()
