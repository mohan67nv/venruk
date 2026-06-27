"""Phase 5 SLA benchmark harness — Sprint P5-1 foundation."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import pytest

from venruk.core.config import load_config
from venruk.core.models import ScanMode
from venruk.pipeline.context import PipelineContext
from venruk.plugins.registry import get_registry
from venruk.stages.discovery import DiscoveryStage
from venruk.stages.scanning import ScannerStage

# Contractual budgets (seconds) — see PHASE5_PERFORMANCE_BUDGETS.md
# P5-1 harness measures discovery + scanning (scanner SLA path).
SMALL_SCANNER_BUDGET_S = 30.0
MEDIUM_SCANNER_BUDGET_S = 300.0  # CI-relaxed; Team+ contractual target is 180s


@dataclass(frozen=True)
class ScanTimingResult:
    fixture: str
    duration_s: float
    budget_s: float
    files_discovered: int

    @property
    def within_budget(self) -> bool:
        return self.duration_s <= self.budget_s


@pytest.fixture
def small_fixture(tmp_path: Path) -> Path:
    root = tmp_path / "small"
    root.mkdir()
    (root / "main.py").write_text("def hello():\n    return 1\n")
    (root / "utils.py").write_text("x = eval('1')  # nosec demo\n")
    return root


@pytest.fixture
def medium_fixture(tmp_path: Path) -> Path:
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(120):
        (root / f"module_{i:03d}.py").write_text(
            f"def fn_{i}():\n    return {i}\n"
        )
    return root


def _timed_scanner_path(root: Path) -> ScanTimingResult:
    config = load_config(root)
    registry = get_registry()
    context = PipelineContext(
        root_path=root,
        config=config,
        registry=registry,
        scan_mode=ScanMode.QUICK,
        modules=["quality"],
    )
    start = time.perf_counter()
    context = DiscoveryStage(config).run(context)
    context = ScannerStage(config).run(context)
    duration = time.perf_counter() - start
    files = len(context.manifest.source_files) if context.manifest else 0
    return ScanTimingResult(
        fixture=root.name,
        duration_s=duration,
        budget_s=0.0,
        files_discovered=files,
    )


@pytest.mark.phase5_sla
def test_small_repo_scanner_path_within_budget(small_fixture: Path) -> None:
    timing = _timed_scanner_path(small_fixture)
    timing = ScanTimingResult(
        fixture=timing.fixture,
        duration_s=timing.duration_s,
        budget_s=SMALL_SCANNER_BUDGET_S,
        files_discovered=timing.files_discovered,
    )
    assert timing.within_budget, (
        f"Small scanner path {timing.duration_s:.2f}s exceeds budget {timing.budget_s}s"
    )
    assert timing.files_discovered >= 2


@pytest.mark.phase5_sla
def test_medium_repo_scanner_path_within_ci_budget(medium_fixture: Path) -> None:
    timing = _timed_scanner_path(medium_fixture)
    timing = ScanTimingResult(
        fixture=timing.fixture,
        duration_s=timing.duration_s,
        budget_s=MEDIUM_SCANNER_BUDGET_S,
        files_discovered=timing.files_discovered,
    )
    assert timing.within_budget, (
        f"Medium scanner path {timing.duration_s:.2f}s exceeds CI budget {timing.budget_s}s"
    )
    assert timing.files_discovered >= 100


@pytest.mark.phase5_sla
def test_harness_discovers_files(small_fixture: Path) -> None:
    timing = _timed_scanner_path(small_fixture)
    assert timing.duration_s > 0
    assert timing.files_discovered > 0
