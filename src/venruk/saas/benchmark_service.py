"""P6-9 — opt-in anonymized outcome benchmark aggregation (Phase 4G.4)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.saas.benchmark_store import OutcomeBenchmarkStore, contribution_now
from venruk.saas.models import BenchmarkMetric

MIN_COHORT_SIZE = 10


class OutcomeBenchmarkService:
    """Privacy-safe cross-tenant outcome comparison for Engineering Benchmark."""

    def __init__(self, project_root: Path | str) -> None:
        self._store = OutcomeBenchmarkStore(project_root)

    def get_opt_in(self, tenant_id: str) -> dict[str, Any]:
        return {"tenant_id": tenant_id, "opt_in": self._store.get_opt_in(tenant_id)}

    def set_opt_in(self, tenant_id: str, enabled: bool) -> dict[str, Any]:
        return {"tenant_id": tenant_id, "opt_in": self._store.set_opt_in(tenant_id, enabled)}

    def contribute_outcome(
        self,
        *,
        tenant_id: str,
        cohort_key: str,
        metric: str,
        before: float,
        after: float,
    ) -> dict[str, Any]:
        if not self._store.get_opt_in(tenant_id):
            raise PermissionError("benchmark opt-in required before contributing outcomes")
        if before <= 0:
            raise ValueError("before value must be positive")
        improvement_pct = round(((after - before) / before) * 100.0, 2)
        row = contribution_now(
            cohort_key=cohort_key,
            metric=metric,
            improvement_pct=improvement_pct,
        )
        self._store.append_contribution(row)
        return {"contributed": True, "improvement_pct": improvement_pct, "cohort_key": cohort_key}

    def peer_improvement(
        self,
        *,
        cohort_key: str,
        metric: str,
        your_value: float,
    ) -> dict[str, Any]:
        rows = self._store.list_contributions(cohort_key=cohort_key, metric=metric)
        peer_count = len(rows)
        if peer_count < MIN_COHORT_SIZE:
            return {
                "available": False,
                "cohort_key": cohort_key,
                "metric": metric,
                "peer_count": peer_count,
                "min_cohort_size": MIN_COHORT_SIZE,
                "improvement_pct": 0.0,
                "headline": "",
            }

        improvements = sorted(row.improvement_pct for row in rows)
        median_improvement = improvements[len(improvements) // 2]

        headline = f"Repos like yours improved {median_improvement:.1f}% on {metric.replace('_', ' ')}"
        return {
            "available": True,
            "cohort_key": cohort_key,
            "metric": metric,
            "peer_count": peer_count,
            "min_cohort_size": MIN_COHORT_SIZE,
            "improvement_pct": median_improvement,
            "your_value": your_value,
            "headline": headline,
        }

    def benchmark(
        self,
        *,
        tenant_id: str,
        metric: str,
        value: float,
        cohort_key: str = "general|medium|tech",
    ) -> BenchmarkMetric:
        peer = self.peer_improvement(cohort_key=cohort_key, metric=metric, your_value=value)
        if not peer["available"]:
            return BenchmarkMetric(
                metric=metric,
                value=value,
                percentile=50,
                sample_size=peer["peer_count"],
                cohort_key=cohort_key,
                improvement_pct=0.0,
                peer_count=peer["peer_count"],
                headline="Insufficient peer cohort — opt in to contribute anonymized outcomes",
            )

        percentile = min(99, max(1, int(value)))
        return BenchmarkMetric(
            metric=metric,
            value=value,
            percentile=percentile,
            sample_size=int(peer["peer_count"]),
            cohort_key=cohort_key,
            improvement_pct=float(peer["improvement_pct"]),
            peer_count=int(peer["peer_count"]),
            headline=str(peer["headline"]),
        )
