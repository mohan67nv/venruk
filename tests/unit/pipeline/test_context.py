"""
Unit tests for PipelineContext.

Tests verify default field values, that construction-time fields survive
stage execution, and that diagnostic fields accumulate correctly.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import ScanMode
from codecto.pipeline.context import PipelineContext
from codecto.plugins.registry import PluginRegistry


@pytest.fixture
def minimal_context(tmp_path: Path) -> PipelineContext:
    return PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


class TestPipelineContextDefaults:
    def test_scan_mode_defaults_to_quick(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.scan_mode == ScanMode.QUICK

    def test_modules_defaults_to_none(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.modules is None

    def test_profile_defaults_to_none(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.profile is None

    def test_changed_only_defaults_to_false(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.changed_only is False

    def test_ai_filter_defaults_to_false(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.ai_filter is False

    def test_manifest_defaults_to_none(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.manifest is None

    def test_ignore_manager_defaults_to_none(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.ignore_manager is None

    def test_changed_files_defaults_to_none(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.changed_files is None

    def test_cached_findings_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.cached_findings == []

    def test_original_source_files_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.original_source_files == []

    def test_scanner_names_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.scanner_names == []

    def test_raw_findings_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.raw_findings == []

    def test_timings_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.timings == {}

    def test_errors_defaults_empty(self, minimal_context: PipelineContext) -> None:
        assert minimal_context.errors == []


class TestPipelineContextMutation:
    def test_errors_can_be_appended(self, minimal_context: PipelineContext) -> None:
        minimal_context.errors.append("stage_x:something went wrong")
        assert len(minimal_context.errors) == 1

    def test_timings_can_be_set(self, minimal_context: PipelineContext) -> None:
        minimal_context.timings["discovery"] = 0.42
        assert minimal_context.timings["discovery"] == pytest.approx(0.42)

    def test_scanner_names_can_be_assigned(self, minimal_context: PipelineContext) -> None:
        minimal_context.scanner_names = ["secrets", "sast"]
        assert minimal_context.scanner_names == ["secrets", "sast"]

    def test_construction_time_fields_unchanged_by_mutation(
        self, minimal_context: PipelineContext
    ) -> None:
        original_path = minimal_context.root_path
        minimal_context.errors.append("oops")
        minimal_context.scanner_names = ["sast"]
        assert minimal_context.root_path is original_path


class TestPipelineContextConstruction:
    def test_explicit_modules(self, tmp_path: Path) -> None:
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
            modules=["secrets", "quality"],
        )
        assert ctx.modules == ["secrets", "quality"]

    def test_explicit_profile(self, tmp_path: Path) -> None:
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
            profile="security",
        )
        assert ctx.profile == "security"

    def test_changed_only_flag(self, tmp_path: Path) -> None:
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
            changed_only=True,
        )
        assert ctx.changed_only is True

    def test_ai_filter_flag(self, tmp_path: Path) -> None:
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
            ai_filter=True,
        )
        assert ctx.ai_filter is True
