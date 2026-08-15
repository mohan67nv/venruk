"""Program 14 stub — consumes ``execution.outcome.recorded`` events.

Full ``OutcomeRuntime`` ships in Program 14 (OLP). This stub proves the
event seam is consumable and writes to ``olp_outcome_inbox.jsonl`` for
downstream organization-learning work.
"""
from __future__ import annotations

from pathlib import Path

from venruk.product.execution.learning import (
    OLP_INBOX_FILENAME,
    ExecutionLearningRuntime,
)


def inbox_path(project_root: Path | str) -> Path:
    return Path(project_root).resolve() / ".venruk" / "store" / OLP_INBOX_FILENAME


def ensure_consumer_registered(project_root: Path | str) -> Path:
    """Idempotent registration via ExecutionLearningRuntime init."""
    ExecutionLearningRuntime(project_root)
    return inbox_path(project_root)
