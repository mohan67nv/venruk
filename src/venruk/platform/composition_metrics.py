"""P6-10 — adaptive composition production metrics."""
from __future__ import annotations

import statistics
from threading import Lock
from typing import Any


class CompositionMetricsRegistry:
    """In-process compose latency + intent accuracy samples for dashboard APIs."""

    def __init__(self) -> None:
        self._latencies: list[float] = []
        self._intents: dict[str, int] = {}
        self._confidences: list[float] = []
        self._lock = Lock()

    def reset(self) -> None:
        with self._lock:
            self._latencies.clear()
            self._intents.clear()
            self._confidences.clear()

    def record(
        self,
        *,
        elapsed_ms: float,
        strategy: str,
        intent_kind: str = "unknown",
        confidence: float = 1.0,
    ) -> None:
        with self._lock:
            if strategy == "adaptive":
                self._latencies.append(elapsed_ms)
            self._intents[intent_kind] = self._intents.get(intent_kind, 0) + 1
            self._confidences.append(confidence)

    def summary(self) -> dict[str, Any]:
        with self._lock:
            latencies = list(self._latencies)
            confidences = list(self._confidences)
            intents = dict(self._intents)
        if not latencies:
            p50 = p95 = 0.0
        else:
            sorted_vals = sorted(latencies)
            p50 = statistics.median(sorted_vals)
            idx = int(len(sorted_vals) * 0.95)
            p95 = sorted_vals[min(idx, len(sorted_vals) - 1)]
        intent_accuracy_pct = round(statistics.mean(confidences) * 100, 2) if confidences else 0.0
        return {
            "compose_latency_ms": {"p50": round(p50, 2), "p95": round(p95, 2)},
            "intent_accuracy_pct": intent_accuracy_pct,
            "intent_distribution": intents,
            "sample_count": len(latencies),
        }


_REGISTRY = CompositionMetricsRegistry()


def get_composition_metrics() -> CompositionMetricsRegistry:
    return _REGISTRY


def reset_composition_metrics() -> None:
    _REGISTRY.reset()


def record_compose_latency(
    elapsed_ms: float,
    *,
    strategy: str,
    intent_kind: str = "unknown",
    confidence: float = 1.0,
) -> None:
    _REGISTRY.record(
        elapsed_ms=elapsed_ms,
        strategy=strategy,
        intent_kind=intent_kind,
        confidence=confidence,
    )
