"""
Unit tests for ScanPipeline and the PipelineStage protocol.

These tests use lightweight stub stages that write known values into the
context so we can verify:
  - stages run in order
  - timing data is recorded per stage
  - errors appended by stages accumulate correctly
  - the pipeline raises for empty stage lists
  - a stage exception propagates to the caller
  - protocol satisfaction is checked at runtime
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import ScanMode
from codecto.pipeline.base import PipelineStage
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.registry import PluginRegistry


# ── Stub stages ──────────────────────────────────────────────────────────────

class RecordingStage:
    """Appends its name to context.errors (used as a call log) and returns context."""

    def __init__(self, label: str) -> None:
        self._label = label

    @property
    def name(self) -> str:
        return self._label

    def run(self, context: PipelineContext) -> PipelineContext:
        context.errors.append(f"ran:{self._label}")
        return context


class TimingWriterStage:
    """Writes a fixed timing value so we can assert it is overwritten by the pipeline."""

    @property
    def name(self) -> str:
        return "timing-writer"

    def run(self, context: PipelineContext) -> PipelineContext:
        context.timings["timing-writer"] = 999.0  # pipeline will overwrite this
        return context


class ExplodingStage:
    """Always raises — used to verify exception propagation."""

    @property
    def name(self) -> str:
        return "exploding"

    def run(self, context: PipelineContext) -> PipelineContext:
        raise RuntimeError("stage kaboom")


class ScanModeWriterStage:
    """Changes scan_mode so we can detect it downstream."""

    @property
    def name(self) -> str:
        return "mode-writer"

    def run(self, context: PipelineContext) -> PipelineContext:
        context.scan_mode = ScanMode.FULL
        return context


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def ctx(tmp_path: Path) -> PipelineContext:
    return PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestScanPipelineConstruction:
    def test_empty_stages_raises(self) -> None:
        with pytest.raises(ValueError, match="at least one stage"):
            ScanPipeline([])

    def test_stage_names_property(self) -> None:
        pipeline = ScanPipeline([RecordingStage("a"), RecordingStage("b")])
        assert pipeline.stage_names == ["a", "b"]


class TestScanPipelineExecution:
    def test_single_stage_runs(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([RecordingStage("only")])
        result = pipeline.execute(ctx)
        assert "ran:only" in result.errors

    def test_stages_run_in_order(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([
            RecordingStage("first"),
            RecordingStage("second"),
            RecordingStage("third"),
        ])
        pipeline.execute(ctx)
        assert ctx.errors == ["ran:first", "ran:second", "ran:third"]

    def test_returns_same_context_object(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([RecordingStage("x")])
        result = pipeline.execute(ctx)
        assert result is ctx

    def test_stage_mutation_is_visible_to_next_stage(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([ScanModeWriterStage(), RecordingStage("reader")])
        result = pipeline.execute(ctx)
        assert result.scan_mode == ScanMode.FULL

    def test_exploding_stage_propagates_exception(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([ExplodingStage()])
        with pytest.raises(RuntimeError, match="kaboom"):
            pipeline.execute(ctx)


class TestScanPipelineTimings:
    def test_each_stage_timing_recorded(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([RecordingStage("alpha"), RecordingStage("beta")])
        pipeline.execute(ctx)
        assert "alpha" in ctx.timings
        assert "beta" in ctx.timings

    def test_pipeline_total_timing_recorded(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([RecordingStage("x")])
        pipeline.execute(ctx)
        assert "_pipeline_total" in ctx.timings

    def test_timings_are_non_negative(self, ctx: PipelineContext) -> None:
        pipeline = ScanPipeline([RecordingStage("t")])
        pipeline.execute(ctx)
        for key, value in ctx.timings.items():
            assert value >= 0, f"Timing {key!r} is negative: {value}"

    def test_pipeline_overwrites_stage_self_written_timing(
        self, ctx: PipelineContext
    ) -> None:
        """
        The pipeline always records authoritative wall-clock timings even if a
        stage incorrectly writes to context.timings[stage.name] itself.
        """
        pipeline = ScanPipeline([TimingWriterStage()])
        pipeline.execute(ctx)
        # Pipeline should have overwritten the bogus 999.0 with a real measurement
        assert ctx.timings.get("timing-writer", 999.0) != 999.0


class TestPipelineStageProtocol:
    def test_recording_stage_satisfies_protocol(self) -> None:
        stage = RecordingStage("x")
        assert isinstance(stage, PipelineStage)

    def test_object_without_name_does_not_satisfy_protocol(self) -> None:
        class BadStage:
            def run(self, ctx: PipelineContext) -> PipelineContext:
                return ctx

        assert not isinstance(BadStage(), PipelineStage)

    def test_object_without_run_does_not_satisfy_protocol(self) -> None:
        class BadStage:
            @property
            def name(self) -> str:
                return "bad"

        assert not isinstance(BadStage(), PipelineStage)
