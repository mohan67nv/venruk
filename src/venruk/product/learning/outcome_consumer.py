"""Program 14 outcome consumer — delegates to OutcomeRuntime when enabled."""
from __future__ import annotations

from pathlib import Path

from venruk.product.execution.learning import OLP_INBOX_FILENAME, register_olp_consumer


def inbox_path(project_root: Path | str) -> Path:
    return Path(project_root).resolve() / ".venruk" / "store" / OLP_INBOX_FILENAME


def ensure_consumer_registered(project_root: Path | str) -> Path:
    """Idempotent registration — OutcomeRuntime when learning ON, stub otherwise."""
    return register_olp_consumer(project_root)
