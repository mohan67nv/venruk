"""ENG-0310 — Experience Search facade (Sprint 4)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.search.api import search_workspace
from venruk.workspace.models import EngineeringWorkspace


def experience_search(
    query: str,
    *,
    workspace: EngineeringWorkspace | None = None,
    project_root: Path | str | None = None,
    categories: list[str] | None = None,
    limit: int = 25,
) -> dict[str, Any]:
    """Experience-layer search — delegates to search.api with experience schema."""
    result = search_workspace(
        query,
        workspace=workspace,
        project_root=project_root,
        categories=categories,
        limit=limit,
    )
    result["schema"] = "experience_search/1.0"
    return result
