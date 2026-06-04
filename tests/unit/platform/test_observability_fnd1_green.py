"""FND1 — observability decorators and scan tier recording."""
from __future__ import annotations

import venruk.platform.observability as obs
from venruk.platform.observability import (
    measure_slo,
    record_scan_pipeline_duration,
    record_workspace_view_duration,
    slo_timer,
)


class _FakeHistogram:
    def __init__(self) -> None:
        self.records: list[tuple[float, dict[str, str]]] = []

    def record(self, value: float, attributes: dict[str, str]) -> None:
        self.records.append((value, attributes))


def test_measure_slo_records_elapsed_ms() -> None:
    hist = _FakeHistogram()

    @measure_slo("workspace_view_cold", hist)
    def work() -> str:
        return "ok"

    assert work() == "ok"
    assert len(hist.records) == 1
    elapsed, attrs = hist.records[0]
    assert elapsed >= 0
    assert attrs["slo"] == "workspace_view_cold"


def test_slo_timer_context_manager() -> None:
    hist = _FakeHistogram()
    with slo_timer("diff_computation", hist, route="diff"):
        pass
    assert hist.records[0][1]["slo"] == "diff_computation"
    assert hist.records[0][1]["route"] == "diff"


def test_record_workspace_view_duration_tags_cache() -> None:
    hist = _FakeHistogram()
    import venruk.platform.observability as obs

    original = obs.workspace_latency
    obs.workspace_latency = hist
    try:
        record_workspace_view_duration(12.5, cache_hit=True)
        record_workspace_view_duration(20.0, cache_hit=False)
    finally:
        obs.workspace_latency = original

    assert hist.records[0][1]["slo"] == "workspace_view_cached"
    assert hist.records[1][1]["slo"] == "workspace_view_cold"


def test_record_scan_pipeline_duration_tiers() -> None:
    hist = _FakeHistogram()
    original = obs.scan_latency
    obs.scan_latency = hist
    try:
        record_scan_pipeline_duration(100.0, lines_scanned=5000)
        record_scan_pipeline_duration(200.0, lines_scanned=50_000)
        record_scan_pipeline_duration(300.0, lines_scanned=150_000)
    finally:
        obs.scan_latency = original

    assert hist.records[0][1]["slo"] == "scan_small_repo"
    assert hist.records[1][1]["slo"] == "scan_medium_repo"
    assert hist.records[2][1]["slo"] == "scan_large_repo"
