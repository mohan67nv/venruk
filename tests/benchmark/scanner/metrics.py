"""Benchmark metrics helpers — recall and taint coverage reporting."""

from __future__ import annotations

import json
from pathlib import Path

from tests.benchmark.scanner.test_owasp_corpus import _rule_ids_for_file

MANIFEST_PATH = Path(__file__).parent / "manifest.json"
CORPUS_DIR = Path(__file__).parent / "vulnerable_samples"


def manifest_recall() -> dict[str, float | int]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = manifest["samples"]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 60),
        "version": manifest.get("version", 0),
    }


def taint_corpus_coverage() -> dict[str, float | int]:
    from venruk.scanners.sast.taint import collect_taint_coverage

    files = (
        "taint_sql_via_replace.py",
        "taint_cmd_via_alias.py",
        "taint_path_via_alias.py",
    )
    totals = {
        "sources_discovered": 0,
        "sinks_discovered": 0,
        "reachable_paths": 0,
        "covered_paths": 0,
    }
    for name in files:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        report = collect_taint_coverage(path.read_text(encoding="utf-8"), name)
        totals["sources_discovered"] += report.sources_discovered
        totals["sinks_discovered"] += report.sinks_discovered
        totals["reachable_paths"] += report.reachable_paths
        totals["covered_paths"] += report.covered_paths
    reachable = totals["reachable_paths"]
    coverage_pct = round(totals["covered_paths"] / reachable * 100, 1) if reachable else 0.0
    totals["coverage_pct"] = coverage_pct
    return totals
