"""Seed corpus ingestor — PR-learning dataset → OutcomeRecords (L1)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.product.learning.models import SEED_CORPUS_SCHEMA, OutcomeRecord
from venruk.product.learning.outcome_runtime import OutcomeRuntime
from venruk.product.learning.store import LearningRepository

DEFAULT_SEED_PATH = Path("docs/engineering/pr_issue_learning_dataset.json")


@dataclass(frozen=True)
class SeedIngestResult:
    ingested: int
    skipped: int
    invalid: int
    entry_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ingested": self.ingested,
            "skipped": self.skipped,
            "invalid": self.invalid,
            "entry_ids": list(self.entry_ids),
        }


class SeedCorpusIngestor:
    """Idempotent ingestion of ``pr_issue_learning_dataset.json``."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        runtime: OutcomeRuntime | None = None,
        store: LearningRepository | None = None,
        seed_path: Path | str | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or LearningRepository(self._root)
        self._runtime = runtime or OutcomeRuntime(self._root, store=self._store)
        self._seed_path = Path(seed_path) if seed_path else self._root / DEFAULT_SEED_PATH

    def ingest(self, *, force: bool = False) -> SeedIngestResult:
        if not self._seed_path.exists():
            return SeedIngestResult(ingested=0, skipped=0, invalid=0, entry_ids=())

        try:
            corpus = json.loads(self._seed_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return SeedIngestResult(ingested=0, skipped=0, invalid=1, entry_ids=())

        if corpus.get("schema") != SEED_CORPUS_SCHEMA:
            return SeedIngestResult(ingested=0, skipped=0, invalid=1, entry_ids=())

        already = self._store.seed_ingested_ids()
        ingested_ids: list[str] = []
        skipped = 0
        invalid = 0

        for entry in corpus.get("entries", []):
            if not isinstance(entry, dict):
                invalid += 1
                continue
            entry_id = str(entry.get("id", ""))
            if not entry_id:
                invalid += 1
                continue
            if entry_id in already and not force:
                skipped += 1
                continue
            try:
                record = self._entry_to_outcome(entry)
            except (KeyError, TypeError, ValueError):
                invalid += 1
                continue
            self._runtime.ingest(record)
            self._store.mark_seed_ingested(entry_id)
            ingested_ids.append(entry_id)

        return SeedIngestResult(
            ingested=len(ingested_ids),
            skipped=skipped,
            invalid=invalid,
            entry_ids=tuple(ingested_ids),
        )

    def _entry_to_outcome(self, entry: dict[str, Any]) -> OutcomeRecord:
        entry_id = str(entry["id"])
        false_positive = bool(entry.get("false_positive", False))
        final_outcome = "rejected" if false_positive else "improvement"
        return OutcomeRecord.build(
            source="seed_corpus",
            outcome_id=entry_id,
            organization="default",
            repository="venruk",
            issue_type=str(entry.get("category", "")),
            root_cause_ref=str(entry.get("root_cause", "")),
            fix_strategy=str(entry.get("fix_pattern", "")),
            final_outcome=final_outcome,
            confidence_predicted=float(entry.get("auto_fix_confidence", 0.0)),
            validation_results={
                "fix_type": entry.get("fix_type"),
                "subsystem": entry.get("subsystem"),
                "symptom": entry.get("symptom"),
            },
            learning_metadata={
                "seed_entry_id": entry_id,
                "tags": list(entry.get("tags", [])),
                "commit_refs": list(entry.get("commit_refs", [])),
                "files_touched": list(entry.get("files_touched", [])),
            },
        )
