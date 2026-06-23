"""
P1.4 — Scan Pipeline Observability characterization tests.

TDD: written BEFORE the implementation.

After P1.4:

1. ScanPipeline.execute() records per-stage {duration_ms, status} on a new
   context.stage_diagnostics dict, including for failing stages.
2. On failure, duration_ms is recorded for the failed stage and the exception
   is re-raised unchanged.
3. ScanService.scan() reads context.stage_diagnostics and writes
   metadata["pipeline"] with the approved V1 schema.

Approved schema
---------------
{
    "schema_version": "pipeline.v1",
    "stages": {
        "<name>": {
            "duration_ms": <float, non-negative>,
            "status": "success" | "failed"
        }
    },
    "total_duration_ms": <float, non-negative>
}

Contract
--------
1.  metadata["pipeline"] present after ScanService.scan().
2.  schema_version == "pipeline.v1".
3.  Every stage that ran appears in stages dict with duration_ms >= 0.
4.  All successful stages have status == "success".
5.  total_duration_ms >= sum of individual stage durations.
6.  A stage that raises records status == "failed" and re-raises.
7.  context.stage_diagnostics is populated by ScanPipeline.execute().
8.  stage_diagnostics entries contain exactly {duration_ms, status}.
9.  metadata["pipeline"] is JSON-serialisable.
10. Existing metadata keys unchanged.
11. Pure helper _build_pipeline_summary is importable and testable.

Groups
------
Group 1: PipelineContext.stage_diagnostics field exists      — 2 tests
Group 2: ScanPipeline records diagnostics on success         — 4 tests
Group 3: ScanPipeline records diagnostics + re-raises on failure — 3 tests
Group 4: metadata["pipeline"] schema correctness             — 5 tests
Group 5: non-regression                                      — 2 tests

Total: 16 tests
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import ScanMode
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.registry import PluginRegistry


# ──────────────────────────────────────────────────────────────────────────────
# Shared helpers / stubs
# ──────────────────────────────────────────────────────────────────────────────

def _ctx(tmp_path: Path) -> PipelineContext:
    return PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


class _OkStage:
    def __init__(self, label: str = "ok-stage") -> None:
        self._label = label

    @property
    def name(self) -> str:
        return self._label

    def run(self, ctx: PipelineContext) -> PipelineContext:
        return ctx


class _FailingStage:
    @property
    def name(self) -> str:
        return "failing-stage"

    def run(self, ctx: PipelineContext) -> PipelineContext:
        raise RuntimeError("intentional test failure")


class _SlowStage:
    """Sleeps briefly so we can assert duration_ms > 0."""

    @property
    def name(self) -> str:
        return "slow-stage"

    def run(self, ctx: PipelineContext) -> PipelineContext:
        import time
        time.sleep(0.01)  # 10 ms — short but measurable
        return ctx


def _svc(tmp_path: Path):
    from codecto.app.scan_service import ScanService
    from codecto.core.config import CodeCTOConfig
    from codecto.plugins.registry import PluginRegistry
    return ScanService(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: PipelineContext.stage_diagnostics field
# ──────────────────────────────────────────────────────────────────────────────

class TestContextStageDiagnosticsField:

    def test_stage_diagnostics_field_exists_on_context(
        self, tmp_path: Path
    ) -> None:
        """
        PipelineContext must have a stage_diagnostics attribute defaulting to
        an empty dict.  This is the new field added by P1.4.
        """
        ctx = _ctx(tmp_path)
        assert hasattr(ctx, "stage_diagnostics"), (
            "PipelineContext is missing 'stage_diagnostics' attribute. "
            "P1.4: add stage_diagnostics: dict[str, dict] field to PipelineContext."
        )
        assert isinstance(ctx.stage_diagnostics, dict)
        assert ctx.stage_diagnostics == {}

    def test_stage_diagnostics_is_independent_per_instance(
        self, tmp_path: Path
    ) -> None:
        """Two PipelineContext instances must not share the same dict (mutable default)."""
        ctx_a = _ctx(tmp_path)
        ctx_b = _ctx(tmp_path)
        ctx_a.stage_diagnostics["x"] = {"duration_ms": 1.0, "status": "success"}
        assert "x" not in ctx_b.stage_diagnostics, (
            "stage_diagnostics is shared between instances — mutable default bug."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: ScanPipeline records diagnostics on success
# ──────────────────────────────────────────────────────────────────────────────

class TestPipelineDiagnosticsSuccess:

    def test_stage_diagnostics_populated_after_execute(
        self, tmp_path: Path
    ) -> None:
        """After execute(), each stage must appear in context.stage_diagnostics."""
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_OkStage("alpha"), _OkStage("beta")])
        pipeline.execute(ctx)

        assert "alpha" in ctx.stage_diagnostics, (
            "context.stage_diagnostics['alpha'] missing after pipeline.execute()."
        )
        assert "beta" in ctx.stage_diagnostics, (
            "context.stage_diagnostics['beta'] missing after pipeline.execute()."
        )

    def test_successful_stage_has_status_success(self, tmp_path: Path) -> None:
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_OkStage("success-stage")])
        pipeline.execute(ctx)

        diag = ctx.stage_diagnostics.get("success-stage", {})
        assert diag.get("status") == "success", (
            f"Expected status 'success', got {diag.get('status')!r}."
        )

    def test_successful_stage_has_non_negative_duration_ms(
        self, tmp_path: Path
    ) -> None:
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_SlowStage()])
        pipeline.execute(ctx)

        diag = ctx.stage_diagnostics.get("slow-stage", {})
        dur = diag.get("duration_ms")
        assert dur is not None, "duration_ms missing from stage_diagnostics."
        assert isinstance(dur, (int, float))
        assert dur >= 0, f"duration_ms must be non-negative, got {dur}."

    def test_slow_stage_duration_ms_reflects_real_elapsed(
        self, tmp_path: Path
    ) -> None:
        """
        A stage that sleeps 10 ms should produce duration_ms >= 5
        (generous lower bound to avoid flakiness on slow CI).
        """
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_SlowStage()])
        pipeline.execute(ctx)

        dur = ctx.stage_diagnostics["slow-stage"]["duration_ms"]
        assert dur >= 5, (
            f"duration_ms={dur} is unexpectedly low for a stage that sleeps 10 ms."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: ScanPipeline records diagnostics + re-raises on failure
# ──────────────────────────────────────────────────────────────────────────────

class TestPipelineDiagnosticsFailure:

    def test_exception_still_propagates(self, tmp_path: Path) -> None:
        """P1.4 must NOT suppress exceptions — they must still propagate."""
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_FailingStage()])
        with pytest.raises(RuntimeError, match="intentional test failure"):
            pipeline.execute(ctx)

    def test_failed_stage_has_status_failed(self, tmp_path: Path) -> None:
        """
        Even though the exception propagates, context.stage_diagnostics must
        record status='failed' for the stage that raised.
        """
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_FailingStage()])

        with pytest.raises(RuntimeError):
            pipeline.execute(ctx)

        diag = ctx.stage_diagnostics.get("failing-stage", {})
        assert diag.get("status") == "failed", (
            f"Expected status 'failed' for the raising stage, "
            f"got {diag.get('status')!r}. "
            "P1.4: record status='failed' before re-raising."
        )

    def test_failed_stage_has_duration_ms(self, tmp_path: Path) -> None:
        """duration_ms must be recorded even for a stage that raises."""
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([_FailingStage()])

        with pytest.raises(RuntimeError):
            pipeline.execute(ctx)

        diag = ctx.stage_diagnostics.get("failing-stage", {})
        assert "duration_ms" in diag, (
            "duration_ms missing from failed stage's diagnostics."
        )
        assert diag["duration_ms"] >= 0


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: metadata["pipeline"] schema correctness
# ──────────────────────────────────────────────────────────────────────────────

class TestMetadataPipelineSchema:

    def _pipeline_meta(self, tmp_path: Path) -> dict:
        result = _svc(tmp_path).scan()
        assert "pipeline" in result.metadata, (
            "metadata['pipeline'] missing after ScanService.scan(). "
            "P1.4: ScanService must write the pipeline summary."
        )
        return result.metadata["pipeline"]

    def test_pipeline_key_present_after_scan(self, tmp_path: Path) -> None:
        meta = self._pipeline_meta(tmp_path)
        assert isinstance(meta, dict)

    def test_schema_version_is_pipeline_v1(self, tmp_path: Path) -> None:
        meta = self._pipeline_meta(tmp_path)
        assert meta.get("schema_version") == "pipeline.v1", (
            f"Expected schema_version 'pipeline.v1', got {meta.get('schema_version')!r}"
        )

    def test_all_six_stages_present(self, tmp_path: Path) -> None:
        """
        The six standard stages must all appear in metadata['pipeline']['stages'].
        """
        meta = self._pipeline_meta(tmp_path)
        stages = meta.get("stages", {})
        expected = {"discovery", "scanning", "correlation", "graph", "enrichment", "risk"}
        missing = expected - set(stages.keys())
        assert not missing, (
            f"metadata['pipeline']['stages'] is missing stages: {missing}"
        )

    def test_all_stage_durations_non_negative(self, tmp_path: Path) -> None:
        meta = self._pipeline_meta(tmp_path)
        for name, diag in meta.get("stages", {}).items():
            dur = diag.get("duration_ms")
            assert dur is not None, (
                f"stages[{name!r}]['duration_ms'] is missing."
            )
            assert isinstance(dur, (int, float))
            assert dur >= 0, (
                f"stages[{name!r}]['duration_ms'] = {dur} is negative."
            )

    def test_total_duration_ms_present_and_non_negative(
        self, tmp_path: Path
    ) -> None:
        meta = self._pipeline_meta(tmp_path)
        total = meta.get("total_duration_ms")
        assert total is not None, (
            "metadata['pipeline']['total_duration_ms'] is missing."
        )
        assert isinstance(total, (int, float))
        assert total >= 0, f"total_duration_ms={total} is negative."

    def test_pipeline_metadata_is_json_serialisable(
        self, tmp_path: Path
    ) -> None:
        meta = self._pipeline_meta(tmp_path)
        try:
            serialised = json.dumps(meta)
        except (TypeError, ValueError) as exc:
            pytest.fail(f"metadata['pipeline'] is not JSON-serialisable: {exc}")
        reparsed = json.loads(serialised)
        assert reparsed["schema_version"] == "pipeline.v1"

    def test_pure_helper_importable(self) -> None:
        """_build_pipeline_summary must be importable from scan_service."""
        from codecto.app.scan_service import _build_pipeline_summary  # P1.4 symbol
        assert callable(_build_pipeline_summary)


# ──────────────────────────────────────────────────────────────────────────────
# Group 5: non-regression
# ──────────────────────────────────────────────────────────────────────────────

class TestNonRegression:

    def test_existing_metadata_keys_still_present(self, tmp_path: Path) -> None:
        """P1.4 must not remove risk_attribution, reachability, ownership, or v2."""
        result = _svc(tmp_path).scan()
        for key in ("risk_attribution", "reachability", "ownership", "risk_attribution_v2"):
            assert key in result.metadata, (
                f"Legacy metadata key '{key}' disappeared after P1.4 — regression."
            )

    def test_existing_timings_still_populated(self, tmp_path: Path) -> None:
        """
        context.timings (legacy float dict) must still be populated by the
        pipeline.  P1.4 adds stage_diagnostics but must not remove timings.
        """
        from codecto.app.scan_service import ScanService

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        svc.scan()
        ctx = svc.last_context
        assert ctx is not None
        assert "discovery" in ctx.timings, (
            "context.timings['discovery'] disappeared — P1.4 must preserve existing timings."
        )
        assert "_pipeline_total" in ctx.timings
