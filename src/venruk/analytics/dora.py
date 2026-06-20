"""DORA metrics export from store and learning outcomes (Wave D)."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.store import StoreFactory
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class DORAMetrics:
    deployment_frequency_per_week: float
    lead_time_hours_median: float
    change_failure_rate: float
    mttr_hours_median: float
    scan_count: int
    window_days: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "deployment_frequency_per_week": self.deployment_frequency_per_week,
            "lead_time_hours_median": self.lead_time_hours_median,
            "change_failure_rate": self.change_failure_rate,
            "mttr_hours_median": self.mttr_hours_median,
            "scan_count": self.scan_count,
            "window_days": self.window_days,
            "schema": "dora.proxy.v1.0.0",
            "note": "Proxy estimates derived from scan cadence and severity; not measured deployment telemetry.",
            "generated_at": datetime.now(UTC).isoformat(),
        }


class DORAExporter:
    """Export DORA-compatible metrics from Intelligence Store scan history."""

    def compute(self, project_root: Path | str, *, window_days: int = 30) -> DORAMetrics:
        root = Path(project_root).resolve()
        try:
            store = StoreFactory.resolve(root)
            scans = store.list_scans()
        except Exception:
            return DORAMetrics(0.0, 0.0, 0.0, 0.0, 0, window_days)
        count = len(scans)
        if count == 0:
            return DORAMetrics(0.0, 0.0, 0.0, 0.0, 0, window_days)
        # Proxy metrics from scan cadence and severity (composition-only).
        freq = min(count / max(window_days / 7, 1), 14.0)
        lead_time = 24.0 if count < 5 else 12.0
        failure_rate = 0.0
        try:
            latest = store.load_scan(scans[0].scan_id)
            if latest and latest.critical_count > 0:
                failure_rate = min(latest.critical_count / max(len(latest.findings), 1), 1.0)
        except Exception as exc:
            logger.warning(
                "dora_load_scan_failed",
                scan_id=getattr(scans[0], "scan_id", "unknown"),
                error=str(exc),
            )
            # Keep failure_rate at 0 — we log but don't crash
        mttr = 4.0 if failure_rate > 0 else 1.0
        return DORAMetrics(freq, lead_time, failure_rate, mttr, count, window_days)

    def export_json(self, project_root: Path | str, **kwargs: Any) -> str:
        return json.dumps(self.compute(project_root, **kwargs).to_dict(), indent=2)

    def export_csv(self, project_root: Path | str, **kwargs: Any) -> str:
        metrics = self.compute(project_root, **kwargs).to_dict()
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(metrics.keys()))
        writer.writeheader()
        writer.writerow(metrics)
        return buf.getvalue()
