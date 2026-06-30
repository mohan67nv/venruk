"""FND4 — materialized fleet summaries (filesystem store)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from venruk.platform.stale_data import DEFAULT_STALE_DATA_POLICY

RepoMaterializationStatus = Literal["current", "stale", "error"]


@dataclass(frozen=True)
class MaterializedRepoSummary:
    org_id: str
    repo_id: str
    computed_at: str
    status: RepoMaterializationStatus
    error: str | None
    staleness_policy: str
    health_score: float
    critical_count: int
    trend_7d: float
    last_scan_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "repo_id": self.repo_id,
            "computed_at": self.computed_at,
            "status": self.status,
            "error": self.error,
            "staleness_policy": self.staleness_policy,
            "health_score": self.health_score,
            "critical_count": self.critical_count,
            "trend_7d": self.trend_7d,
            "last_scan_id": self.last_scan_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MaterializedRepoSummary:
        return cls(
            org_id=str(data.get("org_id", "default")),
            repo_id=str(data["repo_id"]),
            computed_at=str(data.get("computed_at", "")),
            status=str(data.get("status", "current")),  # type: ignore[arg-type]
            error=data.get("error"),
            staleness_policy=str(data.get("staleness_policy", DEFAULT_STALE_DATA_POLICY.staleness_label)),
            health_score=float(data.get("health_score", 0.0)),
            critical_count=int(data.get("critical_count", 0)),
            trend_7d=float(data.get("trend_7d", 0.0)),
            last_scan_id=str(data.get("last_scan_id", "")),
        )


@dataclass(frozen=True)
class MaterializedPortfolioSummary:
    org_id: str
    computed_at: str
    repo_count: int
    critical_count: int
    stale_repos: int
    trend_7d: float
    health_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "computed_at": self.computed_at,
            "repo_count": self.repo_count,
            "critical_count": self.critical_count,
            "stale_repos": self.stale_repos,
            "trend_7d": self.trend_7d,
            "health_score": self.health_score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MaterializedPortfolioSummary:
        return cls(
            org_id=str(data.get("org_id", "default")),
            computed_at=str(data.get("computed_at", "")),
            repo_count=int(data.get("repo_count", 0)),
            critical_count=int(data.get("critical_count", 0)),
            stale_repos=int(data.get("stale_repos", 0)),
            trend_7d=float(data.get("trend_7d", 0.0)),
            health_score=float(data.get("health_score", 0.0)),
        )


class MaterializedFleetStore:
    """Filesystem persistence for fleet materialized views."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._base = self._root / ".venruk" / "store" / "fleet_materialized"
        self._repos = self._base / "repos"
        self._portfolio = self._base / "portfolio"

    def upsert_repo(self, summary: MaterializedRepoSummary) -> None:
        self._repos.mkdir(parents=True, exist_ok=True)
        path = self._repos / f"{summary.repo_id}.json"
        path.write_text(json.dumps(summary.to_dict(), indent=2), encoding="utf-8")

    def get_repo(self, repo_id: str) -> MaterializedRepoSummary | None:
        path = self._repos / f"{repo_id}.json"
        if not path.exists():
            return None
        return MaterializedRepoSummary.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def list_repos(self, org_id: str | None = None) -> tuple[MaterializedRepoSummary, ...]:
        if not self._repos.exists():
            return ()
        out: list[MaterializedRepoSummary] = []
        for path in sorted(self._repos.glob("*.json")):
            try:
                summary = MaterializedRepoSummary.from_dict(json.loads(path.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                continue
            if org_id is None or summary.org_id == org_id:
                out.append(summary)
        return tuple(out)

    def save_portfolio(self, summary: MaterializedPortfolioSummary) -> None:
        self._portfolio.mkdir(parents=True, exist_ok=True)
        path = self._portfolio / f"{summary.org_id}.json"
        path.write_text(json.dumps(summary.to_dict(), indent=2), encoding="utf-8")

    def get_portfolio(self, org_id: str) -> MaterializedPortfolioSummary | None:
        path = self._portfolio / f"{org_id}.json"
        if not path.exists():
            return None
        return MaterializedPortfolioSummary.from_dict(json.loads(path.read_text(encoding="utf-8")))
