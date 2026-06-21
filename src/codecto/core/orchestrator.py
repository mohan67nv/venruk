"""
Scan orchestrator — coordinates plugin execution and result aggregation.

The orchestrator is the central brain of CodeCTO. It:
1. Discovers the project (via Discovery Engine)
2. Selects which scanners to run (based on profile/flags)
3. Configures each scanner
4. Executes scanners (in parallel when possible)
5. Aggregates findings and calculates scores
6. Returns a ScanResult
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from codecto.core.config import CodeCTOConfig, get_profile_modules, load_config
from codecto.core.constants import QUICK_SCAN_MODULES
from codecto.core.discovery import discover_project
from codecto.core.git import get_changed_files, get_repo_name, is_git_repo
from codecto.core.models import (
    Finding,
    ProjectManifest,
    ScanContext,
    ScanMode,
    ScanResult,
)
from codecto.plugins.loader import load_builtin_plugins, load_plugins
from codecto.plugins.registry import PluginRegistry, get_registry
from codecto.scoring.engine import calculate_scores
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:
    """
    Central scan orchestrator.

    Coordinates discovery, plugin loading, scan execution, and
    result aggregation for a single scan run.
    """

    def __init__(
        self,
        root_path: Path | None = None,
        config: CodeCTOConfig | None = None,
    ) -> None:
        self.root_path = root_path or Path.cwd()
        self.config = config or load_config(self.root_path)
        self.registry: PluginRegistry = get_registry()
        self._manifest: ProjectManifest | None = None

    def run(
        self,
        modules: list[str] | None = None,
        profile: str | None = None,
        scan_mode: ScanMode = ScanMode.QUICK,
        changed_only: bool = False,
    ) -> ScanResult:
        """
        Execute a complete scan and return results.

        Args:
            modules: Specific scanner modules to run (e.g., ['secrets', 'sast']).
                     If None, determined by profile or defaults.
            profile: Scan profile name (e.g., 'developer', 'security').
                     Overrides modules if set.
            scan_mode: How this scan was triggered.
            changed_only: Only scan files changed in git.

        Returns:
            Complete ScanResult with findings, scores, and metadata.
        """
        start_time = time.time()

        # ── Step 1: Load plugins ──
        self._load_plugins()

        # ── Step 2: Discover project ──
        manifest = self._discover()

        # ── Step 2b: Process Ignores ──
        from codecto.core.ignore import IgnoreManager
        ignore_manager = IgnoreManager(self.root_path)
        
        # Filter files
        manifest.source_files = [
            f for f in manifest.source_files 
            if not ignore_manager.is_file_ignored(f)
        ]

        # ── Step 3: Resolve which modules to run ──
        scanner_names = self._resolve_modules(modules, profile)

        # ── Step 4: Determine scan mode & changed files ──
        changed_files: list[str] | None = None
        if changed_only or scan_mode == ScanMode.CHANGED:
            scan_mode = ScanMode.CHANGED
            if is_git_repo(self.root_path):
                changed_files = get_changed_files(self.root_path)
                if changed_files:
                    # Filter manifest source files to only changed ones
                    manifest.source_files = [
                        f for f in manifest.source_files if f in changed_files
                    ]
                    logger.info("incremental_scan", changed_files=len(changed_files))
                else:
                    logger.info("no_changes_detected")
            else:
                logger.warning("not_a_git_repo", path=str(self.root_path))

        # ── Step 4b: File Caching ──
        from codecto.core.cache import CacheManager
        cache_manager = CacheManager(self.root_path)
        cached_findings: list[Finding] = []
        original_source_files = list(manifest.source_files)
        
        # Only use cache if we are not doing a targeted incremental scan
        if not changed_files and self.config.scan.cache_enabled:
            modified_files = cache_manager.get_modified_files(original_source_files)
            unchanged_files = [f for f in original_source_files if f not in modified_files]
            
            if unchanged_files:
                cached_findings = cache_manager.get_cached_findings(unchanged_files)
                logger.info("cache_hit", unchanged_files=len(unchanged_files), cached_findings=len(cached_findings))
                
            manifest.source_files = modified_files
            
            if not modified_files:
                logger.info("all_files_cached")

        # ── Step 5: Build scan context ──
        context = ScanContext(
            manifest=manifest,
            config=self.config.model_dump(),
            changed_files=changed_files,
            scan_mode=scan_mode,
        )

        # ── Step 6: Execute scanners ──
        all_findings = self._execute_scanners(scanner_names, context)
        
        # Merge cached findings back in
        all_findings.extend(cached_findings)
        
        # Save new findings to cache
        if self.config.scan.cache_enabled:
            cache_manager.save(original_source_files, all_findings)

        # ── Step 6b: Filter inline ignores ──
        all_findings = [f for f in all_findings if not ignore_manager.is_finding_ignored(f)]

        # ── Step 7: Deduplicate findings ──
        all_findings = self._deduplicate(all_findings)

        # ── Step 8: Calculate scores ──
        scores = calculate_scores(all_findings)

        # ── Step 9: Build result ──
        duration = time.time() - start_time

        result = ScanResult(
            project_name=get_repo_name(self.root_path) or self.root_path.name,
            timestamp=ScanResult().timestamp,  # New timestamp
            duration_seconds=round(duration, 2),
            findings=all_findings,
            scores=scores,
            scanners_run=scanner_names,
            scan_mode=scan_mode,
            profile=profile,
            files_scanned=len(original_source_files),
            lines_scanned=manifest.line_count,  # Technically should be original manifest line count
            languages_detected=list(manifest.languages.keys()),
            frameworks_detected=manifest.frameworks,
        )

        logger.info(
            "scan_complete",
            duration=f"{duration:.2f}s",
            findings=len(all_findings),
            score=scores.overall_score,
            grade=scores.grade.value,
        )

        return result

    def _load_plugins(self) -> None:
        """Load plugins if not already loaded."""
        if self.registry.count == 0:
            try:
                load_plugins(self.registry)
            except Exception:
                pass

            # Fallback to builtin loading (dev mode)
            if self.registry.count == 0:
                load_builtin_plugins(self.registry)

            logger.debug("plugins_ready", count=self.registry.count)

    def _discover(self) -> ProjectManifest:
        """Run project discovery."""
        if self._manifest is None:
            self._manifest = discover_project(
                self.root_path,
                excludes=self.config.scan.exclude,
                max_file_size_kb=self.config.scan.max_file_size_kb,
            )
        return self._manifest

    def _resolve_modules(
        self,
        modules: list[str] | None,
        profile: str | None,
    ) -> list[str]:
        """Determine which scanner modules to run."""
        if modules:
            # Explicit module selection
            return modules

        if profile:
            # Profile-based selection
            return get_profile_modules(profile)

        # Default: quick scan
        return list(QUICK_SCAN_MODULES)

    def _execute_scanners(
        self,
        scanner_names: list[str],
        context: ScanContext,
    ) -> list[Finding]:
        """Execute selected scanners and collect findings."""
        all_findings: list[Finding] = []
        workers = min(self.config.scan.parallel_workers, len(scanner_names))

        if workers <= 1 or len(scanner_names) <= 1:
            # Sequential execution
            for name in scanner_names:
                findings = self._run_single_scanner(name, context)
                all_findings.extend(findings)
        else:
            # Parallel execution
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(self._run_single_scanner, name, context): name
                    for name in scanner_names
                }
                for future in as_completed(futures):
                    name = futures[future]
                    try:
                        findings = future.result()
                        all_findings.extend(findings)
                    except Exception as e:
                        logger.error("scanner_failed", scanner=name, error=str(e))

        return all_findings

    def _run_single_scanner(
        self,
        name: str,
        context: ScanContext,
    ) -> list[Finding]:
        """Run a single scanner plugin."""
        if name not in self.registry:
            logger.warning("scanner_not_available", scanner=name)
            return []

        try:
            plugin = self.registry.get(name)

            # Configure the plugin
            scanner_config = context.config.get(name, {})
            if isinstance(scanner_config, dict):
                plugin.configure(scanner_config)

            # Execute the scan
            scanner_start = time.time()
            findings = plugin.scan(context)
            scanner_duration = time.time() - scanner_start

            logger.info(
                "scanner_complete",
                scanner=name,
                findings=len(findings),
                duration=f"{scanner_duration:.2f}s",
            )

            return findings

        except Exception as e:
            logger.error("scanner_error", scanner=name, error=str(e))
            return []

    def _deduplicate(self, findings: list[Finding]) -> list[Finding]:
        """Remove duplicate findings by fingerprint."""
        seen: set[str] = set()
        unique: list[Finding] = []

        for finding in findings:
            if finding.fingerprint and finding.fingerprint in seen:
                continue
            if finding.fingerprint:
                seen.add(finding.fingerprint)
            unique.append(finding)

        dedup_count = len(findings) - len(unique)
        if dedup_count > 0:
            logger.debug("findings_deduplicated", removed=dedup_count)

        return unique
