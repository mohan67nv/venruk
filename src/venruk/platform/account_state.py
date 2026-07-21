"""Account billing + trial state — file-backed until SaaS auth ships."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from venruk.platform.entitlements import get_tier_entitlements, trial_days
from venruk.platform.tier_gate import Tier


@dataclass
class FeatureGhostUsage:
    feature: str
    first_used_at: str
    last_used_at: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class AccountRecord:
    subject: str
    tenant_id: str
    billing_tier: str = "free"
    trial_started_at: str | None = None
    trial_ends_at: str | None = None
    founding_dev: bool = False
    feature_usage: dict[str, FeatureGhostUsage] = field(default_factory=dict)
    meter_usage: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "tenant_id": self.tenant_id,
            "billing_tier": self.billing_tier,
            "trial_started_at": self.trial_started_at,
            "trial_ends_at": self.trial_ends_at,
            "founding_dev": self.founding_dev,
            "feature_usage": {k: v.to_dict() for k, v in self.feature_usage.items()},
            "meter_usage": dict(self.meter_usage),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AccountRecord:
        usage_raw = payload.get("feature_usage") or {}
        usage = {
            key: FeatureGhostUsage(
                feature=str(value.get("feature", key)),
                first_used_at=str(value["first_used_at"]),
                last_used_at=str(value["last_used_at"]),
            )
            for key, value in usage_raw.items()
        }
        return cls(
            subject=str(payload.get("subject", "")),
            tenant_id=str(payload.get("tenant_id", "default")),
            billing_tier=str(payload.get("billing_tier", "free")),
            trial_started_at=payload.get("trial_started_at"),
            trial_ends_at=payload.get("trial_ends_at"),
            founding_dev=bool(payload.get("founding_dev")),
            feature_usage=usage,
            meter_usage={str(k): int(v) for k, v in (payload.get("meter_usage") or {}).items()},
        )


def _store_root() -> Path:
    return Path(os.environ.get("VENRUK_ACCOUNT_STORE", ".venruk/store/accounts"))


def _account_path(subject: str, tenant_id: str) -> Path:
    digest = hashlib.sha256(f"{subject}:{tenant_id}".encode()).hexdigest()[:24]
    return _store_root() / f"{digest}.json"


class AccountStateStore:
    def load(self, subject: str, tenant_id: str) -> AccountRecord:
        path = _account_path(subject, tenant_id)
        if path.exists():
            return AccountRecord.from_dict(json.loads(path.read_text(encoding="utf-8")))
        return self._bootstrap(subject, tenant_id)

    def save(self, record: AccountRecord) -> None:
        path = _account_path(record.subject, record.tenant_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record.to_dict(), indent=2), encoding="utf-8")

    def _bootstrap(self, subject: str, tenant_id: str) -> AccountRecord:
        override = os.environ.get("VENRUK_BILLING_TIER", "").strip().lower()
        billing = override or "free"
        now = datetime.now(UTC)
        ends = now + timedelta(days=trial_days())
        record = AccountRecord(
            subject=subject,
            tenant_id=tenant_id,
            billing_tier=billing,
            trial_started_at=now.isoformat(),
            trial_ends_at=ends.isoformat(),
        )
        if billing in {"", "free", "community"} and not override:
            self.save(record)
        return record

    def touch_feature(self, subject: str, tenant_id: str, feature: str) -> AccountRecord:
        record = self.load(subject, tenant_id)
        now = datetime.now(UTC).isoformat()
        existing = record.feature_usage.get(feature)
        if existing:
            existing.last_used_at = now
        else:
            record.feature_usage[feature] = FeatureGhostUsage(
                feature=feature,
                first_used_at=now,
                last_used_at=now,
            )
        self.save(record)
        return record

    def increment_meter(
        self, subject: str, tenant_id: str, feature: str
    ) -> tuple[AccountRecord, int]:
        record = self.load(subject, tenant_id)
        bucket = f"{feature}:{datetime.now(UTC).strftime('%Y-%m')}"
        count = record.meter_usage.get(bucket, 0) + 1
        record.meter_usage[bucket] = count
        self.save(record)
        return record, count

    def monthly_meter_count(self, record: AccountRecord, feature: str) -> int:
        bucket = f"{feature}:{datetime.now(UTC).strftime('%Y-%m')}"
        return int(record.meter_usage.get(bucket, 0))


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def is_trial_active(record: AccountRecord, *, now: datetime | None = None) -> bool:
    if record.billing_tier not in {"free", "community", ""}:
        return False
    ends = _parse_dt(record.trial_ends_at)
    if ends is None:
        return False
    current = now or datetime.now(UTC)
    if ends.tzinfo is None:
        ends = ends.replace(tzinfo=UTC)
    return current < ends


def effective_billing_tier(record: AccountRecord, header_tier: str | None = None) -> str:
    if header_tier:
        try:
            normalized = Tier(header_tier.lower()).value
            if normalized not in {"free", "community"}:
                return normalized
        except ValueError:
            pass
    if is_trial_active(record):
        return "trial"
    return record.billing_tier or "free"


def resolve_effective_entitlements(
    record: AccountRecord,
    *,
    header_tier: str | None = None,
) -> dict[str, Any]:
    effective = effective_billing_tier(record, header_tier=header_tier)
    entitlements = get_tier_entitlements("pro" if effective == "trial" else effective)
    trial_active = effective == "trial"
    trial_ends_at = record.trial_ends_at if trial_active else None
    trial_days_left: int | None = None
    if trial_active and record.trial_ends_at:
        ends = _parse_dt(record.trial_ends_at)
        if ends:
            now = datetime.now(UTC)
            if ends.tzinfo is None:
                ends = ends.replace(tzinfo=UTC)
            trial_days_left = max(0, (ends - now).days)

    ghosts: list[dict[str, str]] = []
    if not trial_active and record.billing_tier in {"free", "community"}:
        ent = get_tier_entitlements(record.billing_tier)
        pro_ent = get_tier_entitlements("pro")
        for feature_key in ("venruk_ai", "execution", "knowledge_publishing"):
            usage = record.feature_usage.get(feature_key)
            if not usage:
                continue
            if bool(ent.get(feature_key)) is True:
                continue
            if bool(pro_ent.get(feature_key)) is not True:
                continue
            label = (
                "Venruk AI" if feature_key == "venruk_ai" else feature_key.replace("_", " ").title()
            )
            ghosts.append(
                {
                    "feature": feature_key,
                    "first_used_at": usage.first_used_at,
                    "last_used_at": usage.last_used_at,
                    "message": (
                        f"{label} — available in Pro. "
                        f"You used this {usage.first_used_at[:10]}–{usage.last_used_at[:10]}"
                    ),
                }
            )

    return {
        "billing_tier": record.billing_tier,
        "effective_tier": effective,
        "trial_active": trial_active,
        "trial_ends_at": trial_ends_at,
        "trial_days_left": trial_days_left,
        "founding_dev": record.founding_dev,
        "entitlements": entitlements.to_dict(),
        "ghost_features": ghosts,
    }
