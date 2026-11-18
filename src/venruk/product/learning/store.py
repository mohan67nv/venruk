"""Learning Repository — outcome record store (OLP §12, L1).

Persists OutcomeRecords to ``.venruk/learning/outcome_records.jsonl``.
Events append to ``.venruk/learning/learning_events.jsonl``.
"""
from __future__ import annotations

import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.product.learning.models import (
    CalibrationModel,
    LearningRunSummary,
    OrganizationPattern,
    OutcomeRecord,
    ValidationVerdict,
    WisdomEntry,
)

OUTCOMES_FILENAME = "outcome_records.jsonl"
EVENTS_FILENAME = "learning_events.jsonl"
DEAD_LETTERS_FILENAME = "dead_letters.jsonl"
SEED_STATE_FILENAME = "seed_ingest_state.json"
PATTERNS_FILENAME = "organization_patterns.jsonl"
RUNS_FILENAME = "learning_runs.jsonl"
VERDICTS_FILENAME = "validation_verdicts.jsonl"
CALIBRATION_FILENAME = "calibration_models.jsonl"
WISDOM_FILENAME = "wisdom_entries.jsonl"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class LearningRepository:
    """Append-friendly JSONL store for OutcomeRecords."""

    def __init__(self, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()
        self._learning_dir = self._root / ".venruk" / "learning"
        self._outcomes_path = self._learning_dir / OUTCOMES_FILENAME
        self._events_path = self._learning_dir / EVENTS_FILENAME
        self._dead_letters_path = self._learning_dir / DEAD_LETTERS_FILENAME
        self._seed_state_path = self._learning_dir / SEED_STATE_FILENAME
        self._patterns_path = self._learning_dir / PATTERNS_FILENAME
        self._runs_path = self._learning_dir / RUNS_FILENAME
        self._verdicts_path = self._learning_dir / VERDICTS_FILENAME
        self._calibration_path = self._learning_dir / CALIBRATION_FILENAME
        self._wisdom_path = self._learning_dir / WISDOM_FILENAME
        self._lock = threading.Lock()

    @property
    def learning_dir(self) -> Path:
        return self._learning_dir

    @property
    def outcomes_path(self) -> Path:
        return self._outcomes_path

    @property
    def events_path(self) -> Path:
        return self._events_path

    def append_outcome(self, record: OutcomeRecord) -> OutcomeRecord:
        """Persist outcome; latest record per outcome_id wins on read.

        Append-on-write JSONL (INTEL-B2-2): analytics consumers may aggregate
        all rows; ``outcome_id`` dedupe semantics on read are unchanged.
        """
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._outcomes_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record.to_dict(), default=str) + "\n")
        return record

    def get(self, outcome_id: str) -> OutcomeRecord | None:
        return self._index().get(outcome_id)

    def list_outcomes(
        self,
        *,
        organization: str | None = None,
        source: str | None = None,
    ) -> list[OutcomeRecord]:
        records = list(self._index().values())
        if organization is not None:
            records = [r for r in records if r.organization == organization]
        if source is not None:
            records = [r for r in records if r.source == source]
        return sorted(records, key=lambda r: r.recorded_at)

    def outcome_count(self, *, organization: str | None = None) -> int:
        if organization is None:
            return len(self._index())
        return len([r for r in self._index().values() if r.organization == organization])

    def emit_event(self, event_type: str, payload: dict[str, Any]) -> None:
        record = {
            "event_type": event_type,
            "payload": payload,
            "produced_at": _now_iso(),
        }
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._events_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")

    def dead_letter(self, reason: str, payload: dict[str, Any]) -> None:
        record = {"reason": reason, "payload": payload, "recorded_at": _now_iso()}
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._dead_letters_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")

    def seed_ingested_ids(self) -> set[str]:
        if not self._seed_state_path.exists():
            return set()
        try:
            data = json.loads(self._seed_state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return set()
        return set(str(x) for x in data.get("ingested_ids", []))

    def mark_seed_ingested(self, entry_id: str) -> None:
        ids = self.seed_ingested_ids()
        ids.add(entry_id)
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            self._seed_state_path.write_text(
                json.dumps({"ingested_ids": sorted(ids)}, indent=2),
                encoding="utf-8",
            )

    def append_pattern(self, pattern: OrganizationPattern) -> OrganizationPattern:
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._patterns_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(pattern.to_dict(), default=str) + "\n")
        return pattern

    def list_patterns(self, *, organization: str | None = None) -> list[OrganizationPattern]:
        if not self._patterns_path.exists():
            return []
        latest: dict[str, OrganizationPattern] = {}
        for line in self._patterns_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                pattern = OrganizationPattern.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if organization is None or pattern.organization == organization:
                latest[pattern.pattern_id] = pattern
        return sorted(latest.values(), key=lambda p: p.last_seen)

    def append_run(self, summary: LearningRunSummary) -> LearningRunSummary:
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._runs_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(summary.to_dict(), default=str) + "\n")
        return summary

    def get_run(self, run_id: str) -> LearningRunSummary | None:
        if not self._runs_path.exists():
            return None
        for line in self._runs_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(record.get("run_id")) == run_id:
                return LearningRunSummary.from_dict(record)
        return None

    def list_runs(self, *, organization: str | None = None) -> list[LearningRunSummary]:
        if not self._runs_path.exists():
            return []
        runs: list[LearningRunSummary] = []
        for line in self._runs_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                summary = LearningRunSummary.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if organization is None or summary.organization == organization:
                runs.append(summary)
        return runs

    def append_verdict(self, verdict: ValidationVerdict) -> ValidationVerdict:
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._verdicts_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(verdict.to_dict(), default=str) + "\n")
        return verdict

    def list_verdicts(
        self,
        *,
        organization: str | None = None,
        target_kind: str | None = None,
    ) -> list[ValidationVerdict]:
        if not self._verdicts_path.exists():
            return []
        verdicts: list[ValidationVerdict] = []
        for line in self._verdicts_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                verdict = ValidationVerdict.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if organization is not None and verdict.organization != organization:
                continue
            if target_kind is not None and verdict.target_kind != target_kind:
                continue
            verdicts.append(verdict)
        return verdicts

    def validation_summary(self, *, organization: str | None = None) -> dict[str, Any]:
        verdicts = self.list_verdicts(organization=organization)
        rec = [v for v in verdicts if v.target_kind == "recommendation"]
        pred = [v for v in verdicts if v.target_kind == "prediction"]
        return {
            "total": len(verdicts),
            "recommendation": {
                "count": len(rec),
                "accepted": sum(1 for v in rec if v.verdict == "accepted"),
                "rejected": sum(1 for v in rec if v.verdict == "rejected"),
                "regressions": sum(1 for v in rec if v.regression),
            },
            "prediction": {
                "count": len(pred),
                "accepted": sum(1 for v in pred if v.verdict == "accepted"),
                "rejected": sum(1 for v in pred if v.verdict == "rejected"),
                "regressions": sum(1 for v in pred if v.regression),
                "mean_accuracy": round(
                    sum(v.accuracy for v in pred) / len(pred), 4
                ) if pred else 0.0,
            },
        }

    def append_calibration(self, model: CalibrationModel) -> CalibrationModel:
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._calibration_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(model.to_dict(), default=str) + "\n")
        return model

    def get_active_calibration(
        self,
        organization: str,
        strategy_class: str = "execution",
    ) -> CalibrationModel | None:
        if not self._calibration_path.exists():
            return None
        active: CalibrationModel | None = None
        for line in self._calibration_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                model = CalibrationModel.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if (
                model.organization == organization
                and model.strategy_class == strategy_class
                and model.status == "active"
            ):
                active = model
        return active

    def list_calibrations(
        self, *, organization: str | None = None
    ) -> list[CalibrationModel]:
        if not self._calibration_path.exists():
            return []
        models: list[CalibrationModel] = []
        for line in self._calibration_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                model = CalibrationModel.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if organization is None or model.organization == organization:
                models.append(model)
        return models

    def append_wisdom(self, entry: WisdomEntry) -> WisdomEntry:
        with self._lock:
            self._learning_dir.mkdir(parents=True, exist_ok=True)
            with self._wisdom_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry.to_dict(), default=str) + "\n")
        return entry

    def list_wisdom(
        self,
        *,
        organization: str | None = None,
        status: str | None = None,
    ) -> list[WisdomEntry]:
        if not self._wisdom_path.exists():
            return []
        latest: dict[str, WisdomEntry] = {}
        for line in self._wisdom_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entry = WisdomEntry.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if organization is not None and entry.org_scope != organization:
                continue
            if status is not None and entry.status != status:
                continue
            latest[entry.lesson_id] = entry
        return sorted(latest.values(), key=lambda e: e.last_validated_at)

    def wisdom_summary(self, *, organization: str | None = None) -> dict[str, Any]:
        entries = self.list_wisdom(organization=organization)
        active = [e for e in entries if e.status == "active"]
        retired = [e for e in entries if e.status == "retired"]
        return {
            "total": len(entries),
            "active": len(active),
            "retired": len(retired),
            "mean_confidence": round(
                sum(e.confidence for e in active) / len(active), 4
            ) if active else 0.0,
        }

    def _index(self) -> dict[str, OutcomeRecord]:
        if not self._outcomes_path.exists():
            return {}
        latest: dict[str, OutcomeRecord] = {}
        for line in self._outcomes_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = OutcomeRecord.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            latest[record.outcome_id] = record
        return latest
