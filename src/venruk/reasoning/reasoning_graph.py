"""ENG-0205 — Reasoning Graph consumer (backward-compatible re-export)."""
from __future__ import annotations

from typing import Any

from venruk.reasoning.graph import ReasoningGraphContext, build_reasoning_graph_context
from venruk.workspace.models import EngineeringWorkspace

__all__ = ["ReasoningGraphContext", "build_reasoning_graph", "build_reasoning_graph_context"]


def build_reasoning_graph(
    workspace: EngineeringWorkspace,
    *,
    graph_data: dict[str, Any] | None = None,
) -> ReasoningGraphContext:
    """Derive reasoning graph context from intelligence-supplied graph data."""
    del workspace  # graph data must flow via IntelligenceBundle, not direct intelligence imports
    return build_reasoning_graph_context(graph_data)
