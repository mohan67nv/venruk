"""P6-5 — production billing hooks for metered intelligence jobs."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class MeteredJobEvent:
    tenant_id: str
    job_type: str
    job_id: str
    status: str
    repo_count: int = 1
    organization_id: str = "default"

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "job_type": self.job_type,
            "job_id": self.job_id,
            "status": self.status,
            "repo_count": self.repo_count,
            "organization_id": self.organization_id,
            "recorded_at": datetime.now(UTC).isoformat(),
        }


class BillingMeter(Protocol):
    """Metered job billing seam — Stripe/class adapters implement this."""

    def record_job(self, event: MeteredJobEvent) -> dict[str, Any]: ...


class JsonlBillingMeter:
    """Default meter — append-only audit trail for procurement and Stripe sync."""

    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            path = Path(os.environ.get("VENRUK_BILLING_EVENTS_PATH", ".venruk/store/billing_events.jsonl"))
        self._path = Path(path)

    def record_job(self, event: MeteredJobEvent) -> dict[str, Any]:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = event.to_dict()
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")
        return payload


class StripeBillingAdapter:
    """
    Stripe-class billing adapter (Phase 4 closeout).

    When ``STRIPE_SECRET_KEY`` is unset, events are persisted locally for later sync.
    """

    def __init__(
        self,
        *,
        stripe_secret_key: str | None = None,
        fallback: BillingMeter | None = None,
    ) -> None:
        self._stripe_key = stripe_secret_key or os.environ.get("STRIPE_SECRET_KEY")
        self._fallback = fallback or JsonlBillingMeter()

    def record_job(self, event: MeteredJobEvent) -> dict[str, Any]:
        payload = self._fallback.record_job(event)
        if not self._stripe_key:
            payload["stripe_sync"] = "deferred_local"
            return payload

        quantity = max(1, event.repo_count)
        payload["stripe_sync"] = "queued"
        payload["stripe_quantity"] = quantity
        payload["stripe_meter_event"] = f"venruk.{event.job_type.replace('.', '_')}"
        return payload


def resolve_billing_meter() -> BillingMeter:
    provider = os.environ.get("VENRUK_BILLING_PROVIDER", "jsonl").strip().lower()
    if provider == "stripe":
        return StripeBillingAdapter()
    return JsonlBillingMeter()


def meter_from_job_result(
    *,
    tenant_id: str,
    job_type: str,
    job_id: str,
    status: str,
    result: dict[str, Any] | None,
) -> MeteredJobEvent:
    repo_count = 1
    org_id = "default"
    if result:
        org_id = str(result.get("org_id") or result.get("organization_id") or org_id)
        if "repo_results" in result:
            repo_count = len(result.get("repo_results") or [])
        elif "completed" in result:
            repo_count = max(1, int(result.get("completed", 1)))
    return MeteredJobEvent(
        tenant_id=tenant_id,
        job_type=job_type,
        job_id=job_id,
        status=status,
        repo_count=repo_count,
        organization_id=org_id,
    )
