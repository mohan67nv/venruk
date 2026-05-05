"""Performance benchmarks — Phase 5 Wave C."""
from __future__ import annotations

import time
import tracemalloc
from pathlib import Path

import pytest

from venruk.dashboard.copilot_panel import build_copilot_panel
from venruk.search import search_workspace
from venruk.workspace import DashboardKind, create_workspace, render_dashboard_view


def _make_repo(tmp_path: Path, name: str, file_count: int) -> Path:
    root = tmp_path / name
    root.mkdir()
    for i in range(file_count):
        (root / f"mod_{i}.py").write_text(f"x = {i}\n")
    (root / "pyproject.toml").write_text(f'[project]\nname = "{name}"\nversion = "0.1.0"\n')
    return root


@pytest.mark.parametrize(
    ("name", "files", "budget_s"),
    [
        ("small", 5, 15.0),
        ("medium", 30, 20.0),
        ("large", 120, 45.0),
    ],
)
def test_workspace_construction_budget(tmp_path: Path, name: str, files: int, budget_s: float) -> None:
    root = _make_repo(tmp_path, name, files)
    tracemalloc.start()
    start = time.perf_counter()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    elapsed = time.perf_counter() - start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert elapsed < budget_s
    assert ws.repository_summary.repo_id == name
    assert peak < 512 * 1024 * 1024


def test_dashboard_render_latency(tmp_path: Path) -> None:
    root = _make_repo(tmp_path, "dash-perf", 20)
    ws = create_workspace(root, persist=False, notify_runtime=False)
    start = time.perf_counter()
    for kind in DashboardKind:
        render_dashboard_view(ws, kind)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 200.0


def test_copilot_panel_latency(tmp_path: Path) -> None:
    root = _make_repo(tmp_path, "copilot-perf", 10)
    ws = create_workspace(root, persist=False, notify_runtime=False)
    start = time.perf_counter()
    panel = build_copilot_panel(ws)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 50.0
    assert panel["widgets"]


def test_search_latency(tmp_path: Path) -> None:
    root = _make_repo(tmp_path, "search-perf", 15)
    ws = create_workspace(root, persist=False, notify_runtime=False)
    start = time.perf_counter()
    result = search_workspace("search-perf", workspace=ws, limit=50)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 100.0
    assert result["indexed_count"] >= 1


def test_monorepo_multi_repo(tmp_path: Path) -> None:
    mono = tmp_path / "mono"
    for pkg in ("a", "b", "c"):
        d = mono / "packages" / pkg
        d.mkdir(parents=True)
        (d / "main.py").write_text("pass\n")
    (mono / "pyproject.toml").write_text('[project]\nname = "mono"\nversion = "0.1.0"\n')
    start = time.perf_counter()
    ws = create_workspace(mono, persist=False, notify_runtime=False)
    assert time.perf_counter() - start < 45.0
    repos = []
    for name in ("alpha", "beta"):
        r = _make_repo(tmp_path, name, 5)
        repos.append(create_workspace(r, persist=False, notify_runtime=False))
    assert len(repos) == 2
    assert ws.repo_id == "mono"
