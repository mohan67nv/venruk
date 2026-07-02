"""P6-2 — incremental scan cache invalidation (ADR-017)."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.core.cache import CacheManager


def _init_git_repo(root: Path) -> None:
    import subprocess

    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "p6@test.local"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "P6 Test"], cwd=root, check=True, capture_output=True)
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "app.py"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)


def test_cache_records_git_commit_on_save(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _init_git_repo(root)
    cache = CacheManager(root)
    cache.save(["app.py"], [])
    cache.record_git_commit("abc12345")
    data = json.loads((root / ".venruk" / "cache.json").read_text(encoding="utf-8"))
    assert data.get("git_commit") == "abc12345"


def test_cache_invalidates_on_commit_change(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _init_git_repo(root)
    cache = CacheManager(root)
    cache.save(["app.py"], [])
    cache.record_git_commit("commit-a")
    cache._cache_data["files"]["app.py"] = {"hash": "deadbeef", "findings": []}

    assert cache.invalidate_if_commit_changed("commit-b") is True
    assert cache._cache_data["files"] == {}
    assert cache.cached_git_commit() == "commit-b"


def test_cache_unchanged_when_commit_matches(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    cache = CacheManager(root)
    cache.save(["app.py"], [])
    cache.record_git_commit("same-sha")
    cache._cache_data["files"]["app.py"] = {"hash": "keep", "findings": []}

    assert cache.invalidate_if_commit_changed("same-sha") is False
    assert "app.py" in cache._cache_data["files"]
