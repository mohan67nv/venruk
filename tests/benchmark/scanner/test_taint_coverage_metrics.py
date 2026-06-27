"""Taint coverage metrics gate (Wave B engineering)."""

from __future__ import annotations

from pathlib import Path

from venruk.scanners.sast.taint import collect_taint_coverage

CORPUS = Path(__file__).parent / "vulnerable_samples"

TAINT_SAMPLES = (
    ("taint_sql_via_replace.py", "CC-TNT-001"),
    ("taint_cmd_via_alias.py", "CC-TNT-002"),
    ("taint_path_via_alias.py", "CC-TNT-003"),
)


def test_taint_samples_have_full_path_coverage() -> None:
    """Each T1 taint fixture must have at least one covered reachable path."""
    for filename, _rule in TAINT_SAMPLES:
        source = (CORPUS / filename).read_text(encoding="utf-8")
        report = collect_taint_coverage(source, filename)
        assert report.sources_discovered >= 1, filename
        assert report.reachable_paths >= 1, filename
        assert report.covered_paths >= 1, filename
        assert report.coverage_pct == 100.0, filename


def test_taint_metrics_aggregate() -> None:
    from tests.benchmark.scanner.metrics import taint_corpus_coverage

    stats = taint_corpus_coverage()
    assert stats["reachable_paths"] >= 3
    assert stats["coverage_pct"] == 100.0
