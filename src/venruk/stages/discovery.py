"""
DiscoveryStage — project discovery, ignore rules, incremental filtering,
and cache restoration.

Responsibility boundary
-----------------------
This stage owns these PipelineContext fields (all others must be left
untouched):
  - manifest
  - ignore_manager
  - scan_mode           (may be upgraded to CHANGED)
  - changed_files
  - cached_findings
  - original_source_files

Input  : context with root_path, config, scan_mode, changed_only set.
Output : context with the fields above populated and manifest.source_files
         narrowed to the files that actually need scanning this run.

No scanner plugins are loaded or invoked here.
"""

from __future__ import annotations

import time

from venruk.core.config import VenrukConfig
from venruk.core.discovery import discover_project
from venruk.core.git import get_changed_files, is_git_repo
from venruk.core.models import Finding, ScanMode
from venruk.pipeline.context import PipelineContext
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class DiscoveryStage:
    """
    Discovers the project layout and prepares the file-level scan scope.

    Steps (matching the original Orchestrator behaviour exactly):
      1. Call ``discover_project`` to build the ProjectManifest.
      2. Set up the IgnoreManager and remove ignored files from
         ``manifest.source_files``.
      3. If an incremental scan was requested, narrow the file list to
         git-changed files only.
      4. Apply the cache: load cached findings for unchanged files and
         remove those files from the scan scope so scanners only process
         what has actually changed.
    """

    name = "discovery"

    def __init__(self, config: VenrukConfig) -> None:
        self._config = config

    def run(self, context: PipelineContext) -> PipelineContext:
        manifest = discover_project(
            context.root_path,
            excludes=self._config.scan.exclude,
            max_file_size_kb=self._config.scan.max_file_size_kb,
        )
        context.manifest = manifest

        self._apply_ignores(context)
        self._apply_changed_files(context)
        self._apply_cache(context)

        return context

    # ── Private helpers (each maps to one Orchestrator helper method) ─────────

    def _apply_ignores(self, context: PipelineContext) -> None:
        """Filter manifest.source_files through the IgnoreManager."""
        from venruk.core.ignore import IgnoreManager

        ignore_manager = IgnoreManager(context.root_path)
        context.manifest.source_files = [  # type: ignore[union-attr]
            f for f in context.manifest.source_files  # type: ignore[union-attr]
            if not ignore_manager.is_file_ignored(f)
        ]
        context.ignore_manager = ignore_manager

    def _apply_changed_files(self, context: PipelineContext) -> None:
        """If incremental mode is requested, narrow source files to git-changed ones."""
        if not (context.changed_only or context.scan_mode == ScanMode.CHANGED):
            return

        context.scan_mode = ScanMode.CHANGED

        if not is_git_repo(context.root_path):
            logger.warning("not_a_git_repo", path=str(context.root_path))
            return

        changed_files = get_changed_files(context.root_path)
        if changed_files:
            context.changed_files = changed_files
            context.manifest.source_files = [  # type: ignore[union-attr]
                f for f in context.manifest.source_files  # type: ignore[union-attr]
                if f in changed_files
            ]
            logger.info("incremental_scan", changed_files=len(changed_files))
        else:
            logger.info("no_changes_detected")

    def _apply_cache(self, context: PipelineContext) -> None:
        """
        Load cached findings for unchanged files.

        Sets:
          - context.cached_findings     findings from the previous run
          - context.original_source_files  the full list before cache pruning
          - context.manifest.source_files  narrowed to files that need scanning
        """
        from venruk.core.cache import CacheManager
        from venruk.core.git import get_current_commit

        cache_manager = CacheManager(context.root_path)
        cache_manager.invalidate_if_commit_changed(get_current_commit(context.root_path))
        original_source_files = list(context.manifest.source_files)  # type: ignore[union-attr]
        context.original_source_files = original_source_files

        cached_findings: list[Finding] = []

        if not context.changed_files and self._config.scan.cache_enabled:
            modified_files = cache_manager.get_modified_files(original_source_files)
            unchanged_files = [f for f in original_source_files if f not in modified_files]

            if unchanged_files:
                cached_findings = cache_manager.get_cached_findings(unchanged_files)
                logger.info(
                    "cache_hit",
                    unchanged_files=len(unchanged_files),
                    cached_findings=len(cached_findings),
                )

            context.manifest.source_files = modified_files  # type: ignore[union-attr]

            if not modified_files:
                logger.info("all_files_cached")

        context.cached_findings = cached_findings
