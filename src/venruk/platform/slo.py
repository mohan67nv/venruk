"""Venruk Foundation FND1 — Service Level Objectives as code."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SLOTier(str, Enum):
    P50 = "p50"
    P95 = "p95"
    P99 = "p99"


@dataclass(frozen=True)
class SLO:
    name: str
    description: str
    metric: str
    tier: SLOTier
    target_ms: int | None
    target_pct: float | None
    window_days: int
    error_budget_pct: float
    owner: str = "platform"


VENRUK_SLOS: tuple[SLO, ...] = (
    SLO(
        "workspace_view_cached",
        "Workspace view API — cache hit",
        "venruk.api.workspace.view.latency",
        SLOTier.P95,
        target_ms=200,
        target_pct=None,
        window_days=7,
        error_budget_pct=0.5,
        owner="face",
    ),
    SLO(
        "workspace_view_cold",
        "Workspace view API — cache miss",
        "venruk.api.workspace.view.latency",
        SLOTier.P99,
        target_ms=2000,
        target_pct=None,
        window_days=7,
        error_budget_pct=1.0,
        owner="face",
    ),
    SLO(
        "diff_computation",
        "DiffEngine.compute for repos up to 100k LOC",
        "venruk.workspace.diff.latency",
        SLOTier.P95,
        target_ms=5000,
        target_pct=None,
        window_days=30,
        error_budget_pct=2.0,
        owner="workspace",
    ),
    SLO(
        "pr_comment_delivery",
        "PR comment markdown generation after scan trigger",
        "venruk.pr.comment.delivery.latency",
        SLOTier.P95,
        target_ms=60_000,
        target_pct=None,
        window_days=30,
        error_budget_pct=2.0,
        owner="workflow",
    ),
    SLO(
        "scan_small_repo",
        "Scan completion — repo < 10k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95,
        target_ms=30_000,
        target_pct=None,
        window_days=30,
        error_budget_pct=2.0,
        owner="compute",
    ),
    SLO(
        "scan_medium_repo",
        "Scan completion — 10k-100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95,
        target_ms=120_000,
        target_pct=None,
        window_days=30,
        error_budget_pct=2.0,
        owner="compute",
    ),
    SLO(
        "scan_large_repo",
        "Scan completion — > 100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95,
        target_ms=600_000,
        target_pct=None,
        window_days=30,
        error_budget_pct=5.0,
        owner="compute",
    ),
    SLO(
        "sarif_export",
        "SARIF export for repos up to 10k findings",
        "venruk.export.sarif.latency",
        SLOTier.P95,
        target_ms=10_000,
        target_pct=None,
        window_days=30,
        error_budget_pct=2.0,
        owner="reports",
    ),
    SLO(
        "fleet_portfolio_summary",
        "Fleet portfolio summary read (materialized)",
        "venruk.fleet.portfolio.latency",
        SLOTier.P95,
        target_ms=200,
        target_pct=None,
        window_days=7,
        error_budget_pct=1.0,
        owner="fleet",
    ),
    SLO(
        "api_availability",
        "BFF API availability",
        "venruk.api.availability",
        SLOTier.P99,
        target_ms=None,
        target_pct=99.5,
        window_days=30,
        error_budget_pct=0.5,
        owner="platform",
    ),
    SLO(
        "enterprise_api_availability",
        "Enterprise tier API availability SLA",
        "venruk.api.availability",
        SLOTier.P99,
        target_ms=None,
        target_pct=99.9,
        window_days=30,
        error_budget_pct=0.1,
        owner="platform",
    ),
    SLO(
        "adaptive_compose",
        "Adaptive composition latency — Business tier",
        "venruk.adaptive.compose.latency",
        SLOTier.P95,
        target_ms=500,
        target_pct=None,
        window_days=7,
        error_budget_pct=1.0,
        owner="face",
    ),
    SLO(
        "snapshot_integrity",
        "Snapshot content_hash verification",
        "venruk.store.snapshot.integrity",
        SLOTier.P99,
        target_ms=None,
        target_pct=100.0,
        window_days=7,
        error_budget_pct=0.0,
        owner="store",
    ),
    SLO(
        "scanner_recall",
        "OWASP benchmark recall gate",
        "venruk.benchmark.recall",
        SLOTier.P95,
        target_ms=None,
        target_pct=60.0,
        window_days=7,
        error_budget_pct=0.0,
        owner="compute",
    ),
)

_SLOS_BY_NAME: dict[str, SLO] = {slo.name: slo for slo in VENRUK_SLOS}


def slo_by_name(name: str) -> SLO | None:
    return _SLOS_BY_NAME.get(name)


def error_budget_seconds(slo: SLO) -> float:
    """Remaining error budget window in seconds (formula from docs/slo.md)."""
    return slo.window_days * 86400 * (slo.error_budget_pct / 100.0)


def validate_slos() -> list[str]:
    """Return validation errors; empty list means all SLO definitions are valid."""
    errors: list[str] = []
    if len(VENRUK_SLOS) < 12:
        errors.append(f"Expected at least 12 SLOs, got {len(VENRUK_SLOS)}")
    names: set[str] = set()
    for slo in VENRUK_SLOS:
        if not slo.name or not slo.metric or slo.window_days <= 0:
            errors.append(f"Invalid SLO fields: {slo.name!r}")
        if slo.target_ms is None and slo.target_pct is None:
            errors.append(f"SLO {slo.name!r} must define target_ms or target_pct")
        if slo.name in names:
            errors.append(f"Duplicate SLO name: {slo.name!r}")
        names.add(slo.name)
    return errors
