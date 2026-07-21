"""P-05 Wave 2 — repository view graph lenses (M004 / G-25)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def mini_repo(tmp_path: Path) -> Path:
    pkg = tmp_path / "demo"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "alpha.py").write_text("import demo.beta\n")
    (pkg / "beta.py").write_text("import demo.gamma\n")
    (pkg / "gamma.py").write_text("import demo.alpha\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\nversion = "0.1.0"\n')
    return tmp_path


def test_repository_view_returns_dependency_graph_lenses(mini_repo: Path) -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get(
        "/v1/api/workspace/view/repository",
        params={"project_root": str(mini_repo)},
        headers={
            "X-Venruk-Subject": "developer@local",
            "X-Venruk-Tier": "business",
        },
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload.get("status") == "ok"
    view = payload.get("view") or {}
    widgets = view.get("widgets") or []
    graph = next((w for w in widgets if w.get("id") == "dependency-graph"), None)
    assert graph is not None, "dependency-graph widget missing from repository view"
    assert graph.get("dto_type") == "DependencyGraphDTO"
    lenses = graph.get("lenses") or []
    assert len(lenses) >= 3
    dep = next(item for item in lenses if item["id"] == "dependency")
    diagram = dep.get("diagram") or {}
    assert len(diagram.get("edges") or []) >= 2
    assert diagram.get("metadata", {}).get("cycle_count", 0) >= 1
