"""Unit tests — code search foundation (Wave C)."""
from __future__ import annotations

from venruk.search import SearchCategory, SearchIndex, search_workspace
from venruk.workspace import create_workspace


def _workspace(tmp_path):
    root = tmp_path / "search"
    root.mkdir()
    (root / "app.py").write_text("password = 'leak'\n")
    (root / "pyproject.toml").write_text('[project]\nname = "search"\nversion = "0.1.0"\n')
    return create_workspace(root, persist=False, notify_runtime=False)


def test_search_index_categories(tmp_path) -> None:
    ws = _workspace(tmp_path)
    index = SearchIndex()
    count = index.index_workspace(ws)
    assert count >= 1
    hits = index.search("password", categories=(SearchCategory.FINDINGS,))
    assert hits or index.search("search", categories=(SearchCategory.WORKSPACE,))


def test_search_workspace_api(tmp_path) -> None:
    ws = _workspace(tmp_path)
    result = search_workspace("search", workspace=ws, limit=10)
    assert result["indexed_count"] >= 1
    assert "results" in result


def test_search_empty_query(tmp_path) -> None:
    ws = _workspace(tmp_path)
    result = search_workspace("", workspace=ws)
    assert result["result_count"] == 0
