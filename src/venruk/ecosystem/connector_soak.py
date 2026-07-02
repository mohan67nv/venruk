"""P6-13 — certified connector 30-day pilot soak monitor."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from venruk.ecosystem.marketplace_service import MarketplaceService


@dataclass(frozen=True)
class ConnectorSoakSample:
    plugin_id: str
    enable_ok: bool
    disable_ok: bool
    latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "plugin_id": self.plugin_id,
            "enable_ok": self.enable_ok,
            "disable_ok": self.disable_ok,
            "latency_ms": round(self.latency_ms, 3),
        }


class ConnectorSoakMonitor:
    """Simulate pilot health cycles for certified marketplace connectors."""

    PILOT_DAYS = 30

    def run_cycle(
        self,
        service: MarketplaceService,
        plugin_ids: tuple[str, ...],
    ) -> tuple[ConnectorSoakSample, ...]:
        import time

        samples: list[ConnectorSoakSample] = []
        for plugin_id in plugin_ids:
            start = time.perf_counter()
            enable_ok = disable_ok = False
            try:
                service.enable_connector(plugin_id)
                enable_ok = True
                service.disable_connector(plugin_id)
                disable_ok = True
            except (KeyError, PermissionError):
                pass
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            samples.append(
                ConnectorSoakSample(
                    plugin_id=plugin_id,
                    enable_ok=enable_ok,
                    disable_ok=disable_ok,
                    latency_ms=elapsed_ms,
                )
            )
        return tuple(samples)

    def build_pilot_report(
        self,
        *,
        samples: tuple[ConnectorSoakSample, ...],
        cycles: int,
    ) -> dict[str, Any]:
        passed = all(sample.enable_ok and sample.disable_ok for sample in samples)
        latencies = [sample.latency_ms for sample in samples]
        return {
            "generated_at": datetime.now(UTC).isoformat(),
            "sprint": "P6-13",
            "pilot_days": self.PILOT_DAYS,
            "cycles": cycles,
            "samples": len(samples),
            "connectors": [sample.to_dict() for sample in samples],
            "max_latency_ms": round(max(latencies), 3) if latencies else 0.0,
            "status": "passed" if passed else "failed",
        }
