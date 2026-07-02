"""OWASP corpus recall gate (MRP-02 / ES1)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.benchmark.scanner.test_owasp_corpus import _rule_ids_for_file

from tests.benchmark.scanner.metrics import _rule_ids_for_file

MANIFEST = Path(__file__).parent / "manifest.json"


def test_corpus_recall_meets_v1_threshold() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    min_recall = manifest.get("min_recall_pct", 40) / 100.0

    hits = 0
    for sample in samples:
        sample_path = Path(__file__).parent / "vulnerable_samples" / sample["file"]
        found = _rule_ids_for_file(sample_path)
        expected = set(sample["expected_rule_ids"])
        if found & expected:
            hits += 1

    recall = hits / len(samples) if samples else 0.0
    assert recall >= min_recall, f"recall {recall:.0%} below v5 gate {min_recall:.0%}"
