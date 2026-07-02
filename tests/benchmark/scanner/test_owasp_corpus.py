"""OWASP scanner benchmark harness (Wave A / MRP-01).

Runs manifest-driven recall checks against vulnerable_samples/.
Full recall reporting: tests/benchmark/run_benchmark.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.scanners.sast.corpus_runner import rule_ids_for_source

CORPUS_DIR = Path(__file__).parent / "vulnerable_samples"
MANIFEST = Path(__file__).parent / "manifest.json"


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _rule_ids_for_file(sample_path: Path) -> set[str]:
    source = sample_path.read_text(encoding="utf-8")
    return rule_ids_for_source(source, str(sample_path))


@pytest.mark.parametrize(
    "sample",
    json.loads(MANIFEST.read_text())["samples"],
    ids=lambda s: s["file"],
)
def test_owasp_sample_detects_expected_rules(sample: dict) -> None:
    sample_path = CORPUS_DIR / sample["file"]
    assert sample_path.exists(), f"missing corpus file: {sample_path}"

    found = _rule_ids_for_file(sample_path)
    expected = set(sample["expected_rule_ids"])
    if sample.get("fp_safe"):
        assert not found, f"{sample['file']}: FP panel sample must stay quiet, found {found}"
        return
    overlap = found & expected
    assert len(overlap) >= sample.get("min_findings", 1), (
        f"{sample['file']}: expected one of {expected}, found {found or 'none'}"
    )


def test_manifest_covers_all_corpus_files(manifest: dict) -> None:
    manifest_files = {s["file"] for s in manifest["samples"]}
    corpus_files = {p.name for p in CORPUS_DIR.glob("*.py")}
    assert corpus_files <= manifest_files, (
        f"corpus files missing from manifest: {corpus_files - manifest_files}"
    )


def test_benchmark_rules_non_empty() -> None:
    from tests.benchmark.scanner.metrics import manifest_recall

    report = manifest_recall()
    assert report["samples"] >= 40
