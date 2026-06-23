"""
ScanPipeline — assembles and executes an ordered list of PipelineStages.

The pipeline is the sole coordinator; it knows nothing about what stages do.
In Phase 1 it runs synchronously.  The interface is designed to support
async execution in a future phase without changing call sites:
  - stages could be replaced by AsyncPipelineStage implementations
  - execute() could become async execute() with await stage.run(context)

Usage::

    pipeline = ScanPipeline([DiscoveryStage(config), ScannerStage()])
    context = pipeline.execute(initial_context)
"""

from __future__ import annotations

import time

from codecto.pipeline.base import PipelineStage
from codecto.pipeline.context import PipelineContext
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class ScanPipeline:
    """
    Executes a fixed, ordered sequence of PipelineStages.

    Each stage receives the shared PipelineContext, enriches it, and
    passes it to the next stage.  If a stage raises an unhandled exception
    the pipeline stops and re-raises so the caller can decide how to handle
    the failure (log, fallback, abort).

    For recoverable errors within a stage, the stage should append to
    ``context.errors`` and continue rather than raising.
    """

    def __init__(self, stages: list[PipelineStage]) -> None:
        if not stages:
            raise ValueError("ScanPipeline requires at least one stage.")
        self._stages = list(stages)

    @property
    def stage_names(self) -> list[str]:
        """Ordered list of stage names, for logging and introspection."""
        return [s.name for s in self._stages]

    def execute(self, context: PipelineContext) -> PipelineContext:
        """
        Run all stages in order against the shared context.

        Args:
            context: Initial pipeline context (mutated in-place by stages).

        Returns:
            The enriched context after all stages have run.

        Raises:
            Exception: Re-raised from any stage that raises unexpectedly.
        """
        logger.info(
            "pipeline_start",
            stages=self.stage_names,
            root_path=str(context.root_path),
        )
        total_start = time.perf_counter()

        for stage in self._stages:
            stage_start = time.perf_counter()
            logger.debug("pipeline_stage_start", stage=stage.name)

            try:
                context = stage.run(context)
            except Exception:
                elapsed_ms = (time.perf_counter() - stage_start) * 1000
                context.stage_diagnostics[stage.name] = {
                    "duration_ms": round(elapsed_ms, 2),
                    "status": "failed",
                }
                logger.error("pipeline_stage_failed", stage=stage.name)
                raise  # always re-raise; P1.4 records but never suppresses

            elapsed = time.perf_counter() - stage_start
            elapsed_ms = elapsed * 1000
            context.timings[stage.name] = round(elapsed, 4)
            # P1.4a: if the stage already wrote its own diagnostic (e.g.
            # "skipped" or "failed" from an internally-swallowed path),
            # honour that status and only update duration_ms.  Otherwise
            # record "success" as before.
            if stage.name in context.stage_diagnostics:
                context.stage_diagnostics[stage.name]["duration_ms"] = round(
                    elapsed_ms, 2
                )
            else:
                context.stage_diagnostics[stage.name] = {
                    "duration_ms": round(elapsed_ms, 2),
                    "status": "success",
                }
            logger.debug(
                "pipeline_stage_complete",
                stage=stage.name,
                elapsed_s=f"{elapsed:.3f}",
            )

        total_elapsed = time.perf_counter() - total_start
        context.timings["_pipeline_total"] = round(total_elapsed, 4)
        logger.info(
            "pipeline_complete",
            stages=self.stage_names,
            elapsed_s=f"{total_elapsed:.3f}",
            errors=len(context.errors),
        )
        return context
