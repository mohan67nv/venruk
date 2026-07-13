"""SaaS control plane models — shared by persistence and control plane."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class Tenant:
    tenant_id: str
    name: str
    region: str = "us-east-1"
    sso_provider: str = ""
    sso_configured: bool = False
    data_residency: str = "us"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenchmarkMetric:
    metric: str
    value: float
    percentile: int
    sample_size: int
    cohort_key: str = ""
    improvement_pct: float = 0.0
    peer_count: int = 0
    headline: str = ""


@dataclass
class SSOSession:
    tenant_id: str
    subject: str
    provider: str
    id_token_hash: str
    authenticated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
