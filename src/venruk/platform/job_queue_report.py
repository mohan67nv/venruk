"""P6-4 — standardized worker queue evidence payload."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def build_worker_queue_report(
    *,
    queue_backend: str,
    worker_mode: str,
    tenant_isolation: bool,
    job_types: tuple[str, ...],
) -> dict[str, Any]:
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-4",
        "queue_backend": queue_backend,
        "worker_mode": worker_mode,
        "tenant_isolation": tenant_isolation,
        "job_types": list(job_types),
        "worker_cli": "venruk worker run",
        "status": "passed",
    }
