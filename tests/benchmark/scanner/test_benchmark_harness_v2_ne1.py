"""NE-1 — benchmark harness v2."""

from __future__ import annotations

import json
from pathlib import Path

from tests.benchmark.scanner.metrics import benchmark_report_v2, fp_panel_summary, manifest_recall


def test_manifest_v6_has_at_least_100_vulnerable_samples() -> None:
    manifest = json.loads(
        (Path("tests/benchmark/scanner/manifest.json")).read_text(encoding="utf-8")
    )
    assert manifest["version"] >= 6
    assert manifest["harness"] == "v2"
    vuln = [s for s in manifest["samples"] if not s.get("fp_safe")]
    assert len(vuln) >= 100


def test_recall_meets_ne1_gate() -> None:
    recall = manifest_recall()
    assert recall["recall_pct"] >= recall["min_recall_pct"]


def test_fp_panel_within_limit() -> None:
    fp = fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


def test_benchmark_report_v2_gate_pass() -> None:
    report = benchmark_report_v2()
    assert report["gate_pass"] is True
