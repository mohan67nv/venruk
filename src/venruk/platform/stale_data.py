"""FND4 — stale data policy for workspace responses."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

FreshnessStatus = Literal["fresh", "warn", "stale"]


@dataclass(frozen=True)
class StaleDataPolicy:
    warn_after_seconds: int = 3600
    error_after_seconds: int = 86_400

    @property
    def staleness_label(self) -> str:
        warn_h = max(1, self.warn_after_seconds // 3600)
        error_h = max(1, self.error_after_seconds // 3600)
        return f"warn_after_{warn_h}h|error_after_{error_h}h"


DEFAULT_STALE_DATA_POLICY = StaleDataPolicy()


def compute_data_freshness(
    computed_at: str | datetime | None,
    *,
    policy: StaleDataPolicy | None = None,
) -> dict[str, Any] | None:
    """Derive freshness badge payload from last scan timestamp."""
    if computed_at is None:
        return None
    active = policy or DEFAULT_STALE_DATA_POLICY
    try:
        if isinstance(computed_at, datetime):
            ts = computed_at if computed_at.tzinfo else computed_at.replace(tzinfo=UTC)
        else:
            ts = datetime.fromisoformat(str(computed_at).replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=UTC)
        age_seconds = max(0, int((datetime.now(UTC) - ts.astimezone(UTC)).total_seconds()))
    except (TypeError, ValueError):
        return None

    if age_seconds < active.warn_after_seconds:
        status: FreshnessStatus = "fresh"
    elif age_seconds < active.error_after_seconds:
        status = "warn"
    else:
        status = "stale"

    produced = ts.isoformat()
    return {
        "computed_at": produced,
        "age_seconds": age_seconds,
        "status": status,
    }
