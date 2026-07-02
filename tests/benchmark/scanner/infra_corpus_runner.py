"""Run infrastructure scanners on benchmark corpus files (test harness re-export)."""

from __future__ import annotations

from pathlib import Path

from venruk.scanners.infra.corpus_runner import rule_ids_for_infra_path


def rule_ids_for_infra_file(path: Path) -> set[str]:
    """Return CC-INFRA rule IDs triggered for a corpus file."""
    return rule_ids_for_infra_path(path)
