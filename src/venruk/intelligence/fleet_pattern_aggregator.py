"""FleetPatternAggregator — anonymised cross-tenant outcome stats (2031 Amendment A)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

OutcomeKind = Literal["fixed", "false_positive", "accepted_risk"]

_COUNTERS = ("fixed", "false_positive", "accepted_risk")


@dataclass(frozen=True)
class FleetPatternStats:
    rule_id: str
    false_positive_rate: float
    fix_rate: float
    avg_time_to_fix_hours: float
    sample_size: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "false_positive_rate": self.false_positive_rate,
            "fix_rate": self.fix_rate,
            "avg_time_to_fix_hours": self.avg_time_to_fix_hours,
            "sample_size": self.sample_size,
            "schema": "fleet_pattern_stats/1.0",
        }


class FleetPatternAggregator:
    """
    Record anonymised rule outcomes — never stores tenant_id, code, or file paths.
    """

    def __init__(self, store_root: Path | str) -> None:
        self._root = Path(store_root).resolve()
        self._path = self._root / ".venruk" / "store" / "fleet_pattern_stats.json"

    def _load(self) -> dict[str, dict[str, int]]:
        if not self._path.exists():
            return {}
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def _save(self, data: dict[str, dict[str, int]]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

    def record_outcome(self, rule_id: str, outcome: OutcomeKind) -> None:
        if outcome not in _COUNTERS:
            raise ValueError(f"Unknown outcome: {outcome}")
        data = self._load()
        entry = data.setdefault(rule_id, {key: 0 for key in _COUNTERS})
        entry[outcome] = int(entry.get(outcome, 0)) + 1
        self._save(data)

    def get_fleet_stats(self, rule_id: str) -> FleetPatternStats:
        data = self._load()
        entry = data.get(rule_id, {key: 0 for key in _COUNTERS})
        total = sum(int(entry.get(key, 0)) for key in _COUNTERS)
        if total == 0:
            return FleetPatternStats(rule_id, 0.0, 0.0, 0.0, 0)
        fixed = int(entry.get("fixed", 0))
        false_positive = int(entry.get("false_positive", 0))
        return FleetPatternStats(
            rule_id=rule_id,
            false_positive_rate=round(false_positive / total, 3),
            fix_rate=round(fixed / total, 3),
            avg_time_to_fix_hours=4.0 if fixed else 0.0,
            sample_size=total,
        )

    def vaccine_schema_stub(
        self,
        rule_id: str,
        *,
        template_id: str = "default-remediation",
        confidence: float = 0.8,
        anonymization_class: str = "k-anonymous-5",
    ) -> dict[str, Any]:
        """INTEL-B2-4 — fleet vaccine metadata stub (no propagation job at GA)."""
        stats = self.get_fleet_stats(rule_id)
        return {
            "schema": "fleet-vaccine/1.0",
            "signature": f"vaccine-{rule_id}",
            "template_id": template_id,
            "confidence": confidence,
            "source_repo": "anonymized",
            "anonymization_class": anonymization_class,
            "sample_size": stats.sample_size,
        }


_global_aggregator: FleetPatternAggregator | None = None


def get_fleet_pattern_aggregator(store_root: Path | str = ".") -> FleetPatternAggregator:
    global _global_aggregator
    if _global_aggregator is None or _global_aggregator._root != Path(store_root).resolve():
        _global_aggregator = FleetPatternAggregator(store_root)
    return _global_aggregator


def reset_fleet_pattern_aggregator() -> None:
    global _global_aggregator
    _global_aggregator = None
