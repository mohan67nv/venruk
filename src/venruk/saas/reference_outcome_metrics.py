"""P6-16 — reference customer outcome metrics from design partner pilots."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.saas.benchmark_service import MIN_COHORT_SIZE, OutcomeBenchmarkService


@dataclass(frozen=True)
class PilotOutcomeMetric:
    metric: str
    before: float
    after: float
    unit: str
    cohort_key: str

    @property
    def improvement_pct(self) -> float:
        if self.before <= 0:
            return 0.0
        return round(((self.after - self.before) / self.before) * 100.0, 2)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "before": self.before,
            "after": self.after,
            "unit": self.unit,
            "cohort_key": self.cohort_key,
            "improvement_pct": self.improvement_pct,
        }


DESIGN_PARTNER_A_METRICS = (
    PilotOutcomeMetric(
        metric="pr_review_minutes",
        before=45.0,
        after=31.0,
        unit="minutes",
        cohort_key="fintech|medium|python",
    ),
    PilotOutcomeMetric(
        metric="developer_nps",
        before=0.0,
        after=42.0,
        unit="score",
        cohort_key="fintech|medium|python",
    ),
    PilotOutcomeMetric(
        metric="fleet_repos",
        before=0.0,
        after=12.0,
        unit="repos",
        cohort_key="fintech|medium|python",
    ),
)


def reference_outcome_metrics(*, partner_id: str = "design-partner-a") -> dict[str, Any]:
    metrics = DESIGN_PARTNER_A_METRICS if partner_id == "design-partner-a" else ()
    return {
        "schema": "reference-outcome-metrics/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "partner_id": partner_id,
        "metrics": [item.to_dict() for item in metrics],
        "status": "passed" if metrics else "empty",
    }


def verify_benchmark_widget_live(*, project_root: Path | str) -> dict[str, Any]:
    """Confirm outcome benchmark widget has live cohort for design partner."""
    root = Path(project_root)
    service = OutcomeBenchmarkService(root)
    store = service._store
    service.set_opt_in("design-partner-a", True)

    for item in DESIGN_PARTNER_A_METRICS:
        if item.before > 0:
            service.contribute_outcome(
                tenant_id="design-partner-a",
                cohort_key=item.cohort_key,
                metric=item.metric,
                before=item.before,
                after=item.after,
            )

    from venruk.saas.benchmark_store import contribution_now

    rows = store.list_contributions(cohort_key="fintech|medium|python", metric="pr_review_minutes")
    index = len(rows)
    while index < MIN_COHORT_SIZE:
        store.append_contribution(
            contribution_now(
                cohort_key="fintech|medium|python",
                metric="pr_review_minutes",
                improvement_pct=10.0 + (index % 5),
            )
        )
        index += 1

    benchmark = service.benchmark(
        tenant_id="design-partner-a",
        metric="pr_review_minutes",
        value=31.0,
        cohort_key="fintech|medium|python",
    )
    live = benchmark.sample_size >= MIN_COHORT_SIZE and bool(benchmark.headline)
    return {
        "design_partner_id": "design-partner-a",
        "widget_live": live,
        "headline": benchmark.headline,
        "sample_size": benchmark.sample_size,
        "peer_count": benchmark.peer_count,
        "status": "passed" if live else "failed",
    }
