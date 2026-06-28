"""P6-15 — worker queue HPA metrics from pilot load."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class WorkerHpaRecommendation:
    min_replicas: int
    max_replicas: int
    target_cpu_utilization: int
    target_queue_depth: int
    scale_up_threshold: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "minReplicas": self.min_replicas,
            "maxReplicas": self.max_replicas,
            "targetCPUUtilization": self.target_cpu_utilization,
            "targetQueueDepth": self.target_queue_depth,
            "scaleUpQueueDepth": self.scale_up_threshold,
        }


def recommend_worker_hpa(
    *,
    queue_depth_p95: int,
    worker_cpu_p95_pct: float = 70.0,
    jobs_per_minute: float = 0.0,
) -> dict[str, Any]:
    """Derive HPA settings from pilot queue metrics."""
    max_replicas = min(10, max(2, (queue_depth_p95 // 25) + 1))
    if jobs_per_minute > 120:
        max_replicas = min(16, max_replicas + 2)

    recommendation = WorkerHpaRecommendation(
        min_replicas=1,
        max_replicas=max_replicas,
        target_cpu_utilization=min(80, max(60, int(worker_cpu_p95_pct))),
        target_queue_depth=max(25, queue_depth_p95 // 2),
        scale_up_threshold=max(50, queue_depth_p95),
    )
    return {
        "schema": "worker-hpa/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-15",
        "queue_depth_p95": queue_depth_p95,
        "worker_cpu_p95_pct": worker_cpu_p95_pct,
        "jobs_per_minute": jobs_per_minute,
        "hpa": recommendation.to_dict(),
        "manifest": "deploy/k8s/worker-hpa.yaml",
        "status": "passed",
    }
