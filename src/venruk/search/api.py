"""Public search API — consumes EngineeringWorkspace only."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.app.workspace_service import WorkspaceService
from venruk.search.index import SearchCategory, SearchIndex
from venruk.workspace.models import EngineeringWorkspace


def search_workspace(
    query: str,
    *,
    workspace: EngineeringWorkspace | None = None,
    project_root: Path | str | None = None,
    categories: list[str] | None = None,
    limit: int = 25,
    use_sourcegraph: bool = False,
) -> dict[str, Any]:
    """
    Search reviews, findings, recommendations, policies, and workspace metadata.

    Never queries Scanner directly — indexes EngineeringWorkspace aggregates.
    """
    ws = workspace
    if ws is None:
        if project_root is None:
            raise ValueError("workspace or project_root required")
        ws = WorkspaceService().build(project_root, persist=False, notify_runtime=False)

    cats: tuple[SearchCategory, ...] | None = None
    if categories:
        cats = tuple(SearchCategory(c) for c in categories)

    index = SearchIndex()
    indexed = index.index_workspace(ws)
    hits = index.search(query, categories=cats, limit=limit)
    result = {
        "query": query,
        "indexed_count": indexed,
        "result_count": len(hits),
        "results": [h.to_dict() for h in hits],
        "workspace_id": ws.workspace_id,
    }
    if use_sourcegraph:
        from venruk.integrations.sourcegraph import SourcegraphConnector

        sg = SourcegraphConnector().search(query, limit=limit)
        result["sourcegraph"] = sg
    return result
