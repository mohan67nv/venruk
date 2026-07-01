"""P6-3 — fleet-scale staleness monitor for 500+ repos."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from venruk.platform.stale_data import (
    DEFAULT_STALE_DATA_POLICY,
    StaleDataPolicy,
    compute_data_freshness,
)
from venruk.store import StoreFactory


@dataclass(frozen=True)
class FleetStalenessEntry:
    repo_root: str
    scan_id: str | None
    freshness: dict[str, Any] | None
    has_scan: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_root": self.repo_root,
            "scan_id": self.scan_id,
            "freshness": self.freshness,
            "has_scan": self.has_scan,
        }


@dataclass(frozen=True)
class FleetStalenessReport:
    repo_count: int
    fresh: int
    warn: int
    stale: int
    missing: int
    policy_label: str
    entries: tuple[FleetStalenessEntry, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_count": self.repo_count,
            "fresh": self.fresh,
            "warn": self.warn,
            "stale": self.stale,
            "missing": self.missing,
            "policy_label": self.policy_label,
            "entries": [entry.to_dict() for entry in self.entries],
        }


class FleetStalenessMonitor:
    """Evaluate freshness across many repo roots using store index timestamps only."""

    def __init__(self, *, policy: StaleDataPolicy | None = None) -> None:
        self.policy = policy or DEFAULT_STALE_DATA_POLICY

    def evaluate(self, repo_roots: tuple[str, ...] | list[str]) -> FleetStalenessReport:
        roots = tuple(repo_roots)
        entries: list[FleetStalenessEntry] = []
        fresh = warn = stale = missing = 0

        for repo_root in roots:
            entry = self._evaluate_repo(repo_root)
            entries.append(entry)
            if not entry.has_scan or entry.freshness is None:
                missing += 1
            elif entry.freshness["status"] == "fresh":
                fresh += 1
            elif entry.freshness["status"] == "warn":
                warn += 1
            else:
                stale += 1

        return FleetStalenessReport(
            repo_count=len(roots),
            fresh=fresh,
            warn=warn,
            stale=stale,
            missing=missing,
            policy_label=self.policy.staleness_label,
            entries=tuple(entries),
        )

    def _evaluate_repo(self, repo_root: str) -> FleetStalenessEntry:
        root = Path(repo_root)
        try:
            store = StoreFactory.resolve(root)
            scans = store.list_scans()
        except Exception:
            return FleetStalenessEntry(
                repo_root=str(root),
                scan_id=None,
                freshness=None,
                has_scan=False,
            )

        if not scans:
            return FleetStalenessEntry(
                repo_root=str(root),
                scan_id=None,
                freshness=None,
                has_scan=False,
            )

        latest = scans[0]
        freshness = compute_data_freshness(latest.timestamp, policy=self.policy)
        return FleetStalenessEntry(
            repo_root=str(root),
            scan_id=latest.scan_id,
            freshness=freshness,
            has_scan=True,
        )
