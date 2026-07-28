"""ENG-0800 — Enterprise operation result bundles (Sprint 7)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ENTERPRISE_RESULT_VERSION = "enterprise-result/1.0"
LICENSE_RESULT_VERSION = "license-check/1.0"
PORTFOLIO_VIEW_VERSION = "portfolio-view/1.0"


@dataclass(frozen=True)
class LicenseCheckResult:
    tenant_id: str
    tier: str
    entitled: bool
    seat_limit: int
    seats_used: int
    metering_enabled: bool
    version: str = LICENSE_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "tier": self.tier,
            "entitled": self.entitled,
            "seat_limit": self.seat_limit,
            "seats_used": self.seats_used,
            "metering_enabled": self.metering_enabled,
            "version": self.version,
        }


@dataclass(frozen=True)
class PortfolioViewResult:
    org_id: str
    portfolio: dict[str, Any]
    repos: tuple[dict[str, Any], ...]
    source: str
    version: str = PORTFOLIO_VIEW_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "portfolio": self.portfolio,
            "repos": list(self.repos),
            "source": self.source,
            "version": self.version,
        }


@dataclass(frozen=True)
class EnterpriseOperationResult:
    operation: str
    status: str
    audit_id: str
    result: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    version: str = ENTERPRISE_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "operation": self.operation,
            "status": self.status,
            "audit_id": self.audit_id,
            "result": self.result,
            "version": self.version,
        }
        if self.error:
            payload["error"] = self.error
        return payload
