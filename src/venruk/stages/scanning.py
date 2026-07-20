"""
ScannerStage — plugin loading, module resolution, parallel scanner execution,
and cache persistence.

Responsibility boundary (Phase 2)
----------------------------------
This stage owns exactly these PipelineContext fields:
  - scanner_names
  - scanner_findings

Input  : context with manifest, ignore_manager, cached_findings,
         original_source_files, changed_files, scan_mode, config,
         registry, modules, and profile all set (by DiscoveryStage).
Output : context with scanner_names and scanner_findings populated.
         scanner_findings contains:
           - fresh scanner output merged with cached findings
           - cache persisted for the new findings on disk
         scanner_findings does NOT contain:
           - ignore filtering   (CorrelationStage responsibility)
           - deduplication      (CorrelationStage responsibility)
           - correlation        (CorrelationStage responsibility)

No graph, AI, enrichment, ignore filtering, dedup, or correlation logic
lives here.  Those responsibilities moved to CorrelationStage in Phase 2.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from venruk.core.config import VenrukConfig, get_profile_modules
from venruk.core.constants import QUICK_SCAN_MODULES
from venruk.core.models import Finding, ScanContext
from venruk.pipeline.context import PipelineContext
from venruk.plugins.loader import load_builtin_plugins, load_plugins
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class ScannerStage:
    """
    Loads plugins, runs selected scanners, and collects raw findings.

    Dedup, ignore filtering, and correlation now belong to CorrelationStage.
    This stage only handles plugin mechanics and scanner execution.
    """

    name = "scanning"

    def __init__(self, config: VenrukConfig) -> None:
        self._config = config

    def run(self, context: PipelineContext) -> PipelineContext:
        self._ensure_plugins_loaded(context)

        if context.oss_runners:
            from venruk.scanners.external.runners import run_oss_runners

            runner_msgs = run_oss_runners(context.oss_runners, context.root_path)
            context.errors.extend(runner_msgs)

        scanner_names = self._resolve_modules(context)
        if context.oss_runners and "external" not in scanner_names:
            scanner_names = list(scanner_names) + ["external"]
        context.scanner_names = scanner_names

        scan_context = ScanContext(
            manifest=context.manifest,  # type: ignore[arg-type]
            config=self._config.model_dump(),
            changed_files=context.changed_files,
            scan_mode=context.scan_mode,
        )

        fresh_findings = self._execute_scanners(scanner_names, scan_context, context)

        # Merge with cached findings before handing off to CorrelationStage
        all_findings = fresh_findings + list(context.cached_findings)

        if self._config.scan.cache_enabled:
            from venruk.core.cache import CacheManager

            cache_manager = CacheManager(context.root_path)
            cache_manager.save(context.original_source_files, all_findings)
            from venruk.core.git import get_current_commit

            cache_manager.record_git_commit(get_current_commit(context.root_path))

        context.scanner_findings = all_findings
        return context

    # ── Plugin loading ────────────────────────────────────────────────────────

    def _ensure_plugins_loaded(self, context: PipelineContext) -> None:
        """Load plugins into the registry if none have been loaded yet."""
        if context.registry.count == 0:
            try:
                load_plugins(context.registry)
            except Exception as e:  # noqa: BLE001
                logger.warning(
                    "plugin_load_failed_entrypoints",
                    error=str(e),
                    hint="Falling back to built-in plugins",
                )

            if context.registry.count == 0:
                load_builtin_plugins(context.registry)

            logger.debug("plugins_ready", count=context.registry.count)

        from venruk.scanners.registry import get_scanner_registry

        get_scanner_registry().sync_pipeline_registry(context.registry)

    # ── Module resolution ─────────────────────────────────────────────────────

    def _resolve_modules(self, context: PipelineContext) -> list[str]:
        """Determine which scanner modules to run based on request parameters."""
        if context.modules:
            return context.modules

        if context.profile:
            return get_profile_modules(context.profile)

        return list(QUICK_SCAN_MODULES)

    # ── Scanner execution ─────────────────────────────────────────────────────

    def _execute_scanners(
        self,
        scanner_names: list[str],
        scan_context: ScanContext,
        pipeline_context: PipelineContext,
    ) -> list[Finding]:
        """Execute selected scanners, in parallel when configured."""
        all_findings: list[Finding] = []
        workers = min(self._config.scan.parallel_workers, len(scanner_names))

        if workers <= 1 or len(scanner_names) <= 1:
            for name in scanner_names:
                all_findings.extend(self._run_single_scanner(name, scan_context, pipeline_context))
        else:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(
                        self._run_single_scanner, name, scan_context, pipeline_context
                    ): name
                    for name in scanner_names
                }
                for future in as_completed(futures):
                    name = futures[future]
                    try:
                        all_findings.extend(future.result())
                    except Exception as e:
                        msg = f"scanner_failed:{name}:{e}"
                        logger.error("scanner_failed", scanner=name, error=str(e))
                        pipeline_context.errors.append(msg)

        return all_findings

    def _run_single_scanner(
        self,
        name: str,
        scan_context: ScanContext,
        pipeline_context: PipelineContext,
    ) -> list[Finding]:
        """Configure and run a single scanner plugin; return its findings."""
        if name not in pipeline_context.registry:
            logger.warning("scanner_not_available", scanner=name)
            return []

        try:
            plugin = pipeline_context.registry.get(name)

            scanner_config = self._config.model_dump().get(name, {})
            if isinstance(scanner_config, dict):
                plugin.configure(scanner_config)

            start = time.time()
            findings = plugin.scan(scan_context)
            elapsed = time.time() - start

            logger.info(
                "scanner_complete",
                scanner=name,
                findings=len(findings),
                duration=f"{elapsed:.2f}s",
            )
            return findings

        except Exception as e:
            logger.error("scanner_error", scanner=name, error=str(e))
            pipeline_context.errors.append(f"scanner_error:{name}:{e}")
            return []
