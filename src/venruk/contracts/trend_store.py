"""Trend Store — append-only metric series (no duplicate snapshot storage)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TrendPoint:
    snapshot_id: str
    produced_at: str
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "produced_at": self.produced_at,
            "metrics": self.metrics,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TrendPoint:
        return cls(
            snapshot_id=str(data["snapshot_id"]),
            produced_at=str(data["produced_at"]),
            metrics=dict(data.get("metrics", {})),
        )


class TrendStore:
    """Append-only trend points at .venruk/store/trends.jsonl."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "trends.jsonl"

    def append(self, snapshot_id: str, metrics: dict[str, Any], *, produced_at: datetime | None = None) -> None:
        point = TrendPoint(
            snapshot_id=snapshot_id,
            produced_at=(produced_at or datetime.now(UTC)).isoformat(),
            metrics=metrics,
        )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(point.to_dict()) + "\n")

    def list_recent(self, *, limit: int = 50) -> tuple[TrendPoint, ...]:
        if not self._path.exists():
            return ()
        lines = self._path.read_text(encoding="utf-8").splitlines()
        out: list[TrendPoint] = []
        for line in reversed(lines[-limit:]):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(TrendPoint.from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
        return tuple(reversed(out))

    def series(self, metric: str, *, limit: int = 20) -> list[dict[str, Any]]:
        points = self.list_recent(limit=limit)
        return [{"at": p.produced_at, "value": p.metrics.get(metric)} for p in points if metric in p.metrics]

    def all_series(self, *, limit: int = 20) -> dict[str, list[dict[str, Any]]]:
        keys = (
            "repository_health",
            "risk_score",
            "technical_debt",
            "architecture_score",
            "momentum",
        )
        return {k: self.series(k, limit=limit) for k in keys}
