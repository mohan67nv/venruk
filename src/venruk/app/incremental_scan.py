"""Incremental scan orchestration — P6-E1 / P6-2."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.core.config import VenrukConfig, load_config
from venruk.core.git import get_current_commit, get_changed_files, is_git_repo
from venruk.core.models import ScanMode, ScanResult
from venruk.core.cache import CacheManager


@dataclass(frozen=True)
class IncrementalScanStats:
    git_commit: str | None
    cache_invalidated: bool
    changed_files: int
    cached_findings: int
    files_to_scan: int
    parallel_workers: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "git_commit": self.git_commit,
            "cache_invalidated": self.cache_invalidated,
            "changed_files": self.changed_files,
            "cached_findings": self.cached_findings,
            "files_to_scan": self.files_to_scan,
            "parallel_workers": self.parallel_workers,
        }


def prepare_incremental_scan(
    root_path: Path,
    *,
    config: VenrukConfig | None = None,
) -> IncrementalScanStats:
    """Inspect git + cache state before an incremental scan (ADR-017)."""
    cfg = config or load_config(root_path)
    cache = CacheManager(root_path)
    commit = get_current_commit(root_path)
    invalidated = cache.invalidate_if_commit_changed(commit)

    changed: list[str] = []
    if is_git_repo(root_path):
        try:
            changed = get_changed_files(root_path)
        except Exception:
            changed = []

    modified = cache.get_modified_files([]) if not changed else changed
    cached_count = len(cache.get_cached_findings([])) if not invalidated else 0

    return IncrementalScanStats(
        git_commit=commit,
        cache_invalidated=invalidated,
        changed_files=len(changed),
        cached_findings=cached_count,
        files_to_scan=len(modified) if modified else len(changed),
        parallel_workers=cfg.scan.parallel_workers,
    )


def incremental_metadata(stats: IncrementalScanStats) -> dict[str, Any]:
    return {"incremental": stats.to_dict()}
