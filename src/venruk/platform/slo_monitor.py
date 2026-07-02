"""P6-10 — SLA monitoring and platform health status."""
from __future__ import annotations

import time
from dataclasses import dataclass
from threading import Lock
from typing import Any

from venruk.platform.health import liveness_payload, readiness_payload
from venruk.platform.slo import VENRUK_SLOS, slo_by_name


@dataclass(frozen=True)
class RequestSample:
    timestamp: float
    status_code: int


class SLAMonitor:
    """In-process request sampler for availability burn calculation."""

    def __init__(self, *, window_seconds: int = 3600) -> None:
        self._window_seconds = window_seconds
        self._samples: list[RequestSample] = []
        self._lock = Lock()

    def reset(self) -> None:
        with self._lock:
            self._samples.clear()

    def record(self, *, status_code: int) -> None:
        now = time.time()
        with self._lock:
            self._samples.append(RequestSample(timestamp=now, status_code=status_code))
            cutoff = now - self._window_seconds
            self._samples = [sample for sample in self._samples if sample.timestamp >= cutoff]

    def availability_pct(self) -> float:
        with self._lock:
            if not self._samples:
                return 100.0
            success = sum(1 for sample in self._samples if sample.status_code < 500)
            return round(100.0 * success / len(self._samples), 3)

    def error_budget_remaining_pct(self, slo_name: str) -> float:
        slo = slo_by_name(slo_name)
        if slo is None or slo.target_pct is None:
            return 100.0
        current = self.availability_pct()
        if current >= slo.target_pct:
            return round(min(100.0, slo.error_budget_pct + (current - slo.target_pct)), 3)
        burned = slo.target_pct - current
        return round(max(0.0, slo.error_budget_pct - burned), 3)

    def platform_health(self) -> dict[str, Any]:
        enterprise = slo_by_name("enterprise_api_availability")
        adaptive = slo_by_name("adaptive_compose")
        live = liveness_payload(service="venruk-api")
        _, ready = readiness_payload(service="venruk-api")
        availability = self.availability_pct()
        return {
            "status": "ok" if live.get("status") == "ok" and ready.get("status") == "ok" else "degraded",
            "probes": {"live": live, "ready": ready},
            "availability_pct": availability,
            "enterprise_sla_target_pct": enterprise.target_pct if enterprise else 99.9,
            "enterprise_sla_met": availability >= (enterprise.target_pct if enterprise else 99.9),
            "error_budget_remaining_pct": self.error_budget_remaining_pct("enterprise_api_availability"),
            "adaptive_compose_target_ms_p95": adaptive.target_ms if adaptive else 500,
            "slos": [
                {
                    "name": slo.name,
                    "metric": slo.metric,
                    "target_ms": slo.target_ms,
                    "target_pct": slo.target_pct,
                    "error_budget_pct": slo.error_budget_pct,
                }
                for slo in VENRUK_SLOS
            ],
        }


_MONITOR = SLAMonitor()


def get_sla_monitor() -> SLAMonitor:
    return _MONITOR


def reset_sla_monitor() -> None:
    _MONITOR.reset()
