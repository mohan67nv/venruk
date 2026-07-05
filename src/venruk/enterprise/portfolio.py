"""ENG-0812 — Portfolio Management — fleet materialized views (Sprint 7, closes V-07)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.enterprise.result import PortfolioViewResult
from venruk.fleet.materialized_store import MaterializedFleetStore
from venruk.fleet.materializer import FleetMaterializationWorker


class PortfolioManager:
    """Multi-repo portfolio views on fleet materialized store."""

    ENG_ID = "ENG-0812"

    def __init__(self, *, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._store = MaterializedFleetStore(self._root)
        self._materializer = FleetMaterializationWorker(self._root, store=self._store)

    def get_view(self, org_id: str, *, recompute: bool = False) -> PortfolioViewResult:
        portfolio = self._store.get_portfolio(org_id)
        source = "materialized_store"
        if portfolio is None or recompute:
            portfolio = self._materializer.recompute_portfolio(org_id)
            source = "recomputed"
        repos = self._store.list_repos(org_id)
        return PortfolioViewResult(
            org_id=org_id,
            portfolio=portfolio.to_dict(),
            repos=tuple(r.to_dict() for r in repos),
            source=source,
        )

    def list_org_ids(self) -> list[str]:
        repos = self._store.list_repos()
        return sorted({r.org_id for r in repos})

    def summary_for_health(self, org_id: str) -> dict[str, Any]:
        view = self.get_view(org_id)
        return {
            "org_id": org_id,
            "repo_count": view.portfolio.get("repo_count", 0),
            "critical_count": view.portfolio.get("critical_count", 0),
            "health_score": view.portfolio.get("health_score", 0.0),
            "stale_repos": view.portfolio.get("stale_repos", 0),
        }
