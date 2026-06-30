"""Venruk Foundation FND1 — OpenTelemetry instrumentation and SLO timers."""
from __future__ import annotations

import functools
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, ParamSpec, TypeVar

try:
    from opentelemetry import metrics, trace
    from opentelemetry.metrics import Histogram

    _OTEL_AVAILABLE = True
except ImportError:  # pragma: no cover - guarded by dependency in pyproject
    metrics = None  # type: ignore[assignment]
    trace = None  # type: ignore[assignment]
    Histogram = Any  # type: ignore[misc, assignment]
    _OTEL_AVAILABLE = False

P = ParamSpec("P")
R = TypeVar("R")

tracer = trace.get_tracer("venruk") if _OTEL_AVAILABLE else None
meter = metrics.get_meter("venruk") if _OTEL_AVAILABLE else None

_LATENCY_BUCKETS = (50, 100, 200, 500, 1000, 2000, 5000, 10_000, 60_000, 600_000)


def _histogram(name: str, *, unit: str = "ms") -> Histogram | None:
    if meter is None:
        return None
    return meter.create_histogram(
        name,
        unit=unit,
        explicit_bucket_boundaries_advisory=list(_LATENCY_BUCKETS),
    )


workspace_latency = _histogram("venruk.api.workspace.view.latency")
scan_latency = _histogram("venruk.scan.pipeline.latency")
pr_delivery_latency = _histogram("venruk.pr.comment.delivery.latency")
diff_latency = _histogram("venruk.workspace.diff.latency")
sarif_export_latency = _histogram("venruk.export.sarif.latency")
fleet_portfolio_latency = _histogram("venruk.fleet.portfolio.latency")
snapshot_read_latency = _histogram("venruk.snapshot.read.latency")

if meter is not None:
    error_budget_gauge = meter.create_gauge("venruk.slo.error_budget_remaining", unit="%")
    scan_success_rate = meter.create_gauge("venruk.scan.success_rate")
    findings_count_delta = meter.create_gauge("venruk.findings.count_delta")
    coverage_regression = meter.create_gauge("venruk.scan.coverage_pct")
    false_positive_rate = meter.create_gauge("venruk.findings.fp_rate")
    precision_trend_30d = meter.create_gauge("venruk.findings.precision_30d")
    content_hash_verify = meter.create_gauge("venruk.snapshot.hash_ok")
    deser_error_rate = meter.create_gauge("venruk.snapshot.deser_errors")
    api_error_rate = meter.create_gauge("venruk.api.error_rate")
else:  # pragma: no cover
    error_budget_gauge = None
    scan_success_rate = None
    findings_count_delta = None
    coverage_regression = None
    false_positive_rate = None
    precision_trend_30d = None
    content_hash_verify = None
    deser_error_rate = None
    api_error_rate = None


def record_histogram(histogram: Histogram | None, slo_name: str, elapsed_ms: float, **attrs: str) -> None:
    if histogram is None:
        return
    attributes = {"slo": slo_name, **attrs}
    histogram.record(elapsed_ms, attributes)


@contextmanager
def slo_timer(slo_name: str, histogram: Histogram | None, **attrs: str) -> Iterator[None]:
    start = time.monotonic()
    try:
        yield
    finally:
        record_histogram(histogram, slo_name, (time.monotonic() - start) * 1000, **attrs)


def measure_slo(slo_name: str, histogram: Histogram | None) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Sync decorator — records elapsed ms on the given histogram."""

    def decorator(fn: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            with slo_timer(slo_name, histogram):
                return fn(*args, **kwargs)

        return wrapper

    return decorator


def record_scan_pipeline_duration(elapsed_ms: float, *, lines_scanned: int = 0) -> None:
    tier = "scan_small_repo"
    if lines_scanned >= 100_000:
        tier = "scan_large_repo"
    elif lines_scanned >= 10_000:
        tier = "scan_medium_repo"
    record_histogram(scan_latency, tier, elapsed_ms, tier=tier)


def record_sarif_export_duration(elapsed_ms: float) -> None:
    record_histogram(sarif_export_latency, "sarif_export", elapsed_ms)
