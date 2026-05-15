"""Diff engine determinism contract — Face S2."""
from __future__ import annotations

from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.workspace import create_workspace
from venruk.workspace.diff import DiffEngine, diff_snapshots, diff_workspaces


def test_diff_workspaces_is_deterministic(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("print('hello')\n")
    (root / "pyproject.toml").write_text('[project]\nname = "repo"\nversion = "0.1.0"\n')

    before = create_workspace(root, persist=False, notify_runtime=False)
    after = create_workspace(root, persist=False, notify_runtime=False)

    first = diff_workspaces(before, after)
    second = diff_workspaces(before, after)
    assert first == second
    assert first.to_dict() == second.to_dict()


def test_diff_snapshots_is_deterministic(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("print('hello')\n")
    (root / "pyproject.toml").write_text('[project]\nname = "repo"\nversion = "0.1.0"\n')

    before_ws = create_workspace(root, persist=False, notify_runtime=False)
    after_ws = create_workspace(root, persist=False, notify_runtime=False)
    before = IntelligenceSnapshot.from_workspace(before_ws, tenant_id="default")
    after = IntelligenceSnapshot.from_workspace(after_ws, tenant_id="default")

    first = diff_snapshots(before, after)
    second = diff_snapshots(before, after)
    assert first == second


def test_diff_engine_compute_matches_snapshot_diff(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("print('hello')\n")
    (root / "pyproject.toml").write_text('[project]\nname = "repo"\nversion = "0.1.0"\n')

    before_ws = create_workspace(root, persist=False, notify_runtime=False)
    after_ws = create_workspace(root, persist=False, notify_runtime=False)
    before = IntelligenceSnapshot.from_workspace(before_ws, tenant_id="default")
    after = IntelligenceSnapshot.from_workspace(after_ws, tenant_id="default")

    result = DiffEngine.compute(before, after)
    legacy = diff_snapshots(before, after)
    assert result.as_workspace_diff() == legacy
