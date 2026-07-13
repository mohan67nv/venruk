"""P6-9 — anonymized outcome benchmark persistence."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BenchmarkContribution:
    cohort_key: str
    metric: str
    improvement_pct: float
    contributed_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "cohort_key": self.cohort_key,
            "metric": self.metric,
            "improvement_pct": self.improvement_pct,
            "contributed_at": self.contributed_at,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> BenchmarkContribution:
        return cls(
            cohort_key=str(payload["cohort_key"]),
            metric=str(payload["metric"]),
            improvement_pct=float(payload["improvement_pct"]),
            contributed_at=str(payload.get("contributed_at", "")),
        )


class OutcomeBenchmarkStore:
    """File-backed store for privacy-safe cross-tenant outcome aggregates."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._dir = self._root / ".venruk" / "benchmark"
        self._contributions_path = self._dir / "contributions.jsonl"
        self._opt_in_path = self._dir / "opt_in.json"

    def list_contributions(
        self,
        *,
        cohort_key: str | None = None,
        metric: str | None = None,
    ) -> list[BenchmarkContribution]:
        if not self._contributions_path.exists():
            return []
        rows: list[BenchmarkContribution] = []
        for line in self._contributions_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = BenchmarkContribution.from_dict(json.loads(line))
            if cohort_key is not None and row.cohort_key != cohort_key:
                continue
            if metric is not None and row.metric != metric:
                continue
            rows.append(row)
        return rows

    def append_contribution(self, contribution: BenchmarkContribution) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        with self._contributions_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(contribution.to_dict()) + "\n")

    def seed_contributions(self, rows: list[BenchmarkContribution]) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        payload = "\n".join(json.dumps(row.to_dict()) for row in rows)
        if payload:
            payload += "\n"
        self._contributions_path.write_text(payload, encoding="utf-8")

    def get_opt_in(self, tenant_id: str) -> bool:
        payload = self._load_opt_in()
        return tenant_id in payload.get("enabled", [])

    def set_opt_in(self, tenant_id: str, enabled: bool) -> bool:
        payload = self._load_opt_in()
        enabled_set = set(payload.get("enabled", []))
        if enabled:
            enabled_set.add(tenant_id)
        else:
            enabled_set.discard(tenant_id)
        self._save_opt_in({"enabled": sorted(enabled_set)})
        return enabled

    def _load_opt_in(self) -> dict[str, Any]:
        if not self._opt_in_path.exists():
            return {"enabled": []}
        return json.loads(self._opt_in_path.read_text(encoding="utf-8"))

    def _save_opt_in(self, payload: dict[str, Any]) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        self._opt_in_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def contribution_now(*, cohort_key: str, metric: str, improvement_pct: float) -> BenchmarkContribution:
    return BenchmarkContribution(
        cohort_key=cohort_key,
        metric=metric,
        improvement_pct=improvement_pct,
        contributed_at=datetime.now(UTC).isoformat(),
    )
