"""GATE-NE1 — unified benchmark certification (NE-7)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.benchmark.scanner.metrics import (
    critical_reachability_attach,
    design_partner_fp_panel_summary,
    gate_ne1_fp_panel_summary,
    gate_ne1_recall,
    gate_ne1_report,
    js_ts_corpus_recall,
    manifest_recall,
)


def test_manifest_v6_has_at_least_100_vulnerable_samples() -> None:
    manifest = json.loads(Path("tests/benchmark/scanner/manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] >= 6
    vuln = [s for s in manifest["samples"] if not s.get("fp_safe")]
    assert len(vuln) >= 100


def test_gate_ne1_recall_meets_target() -> None:
    report = gate_ne1_recall()
    assert report["samples"] >= 100
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_gate_ne1_fp_panels_within_limit() -> None:
    fp = gate_ne1_fp_panel_summary()
    partner = design_partner_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]
    assert partner["fp_rate_pct"] <= partner["max_fp_panel_pct"]


def test_reachability_attach_meets_ne7_gate() -> None:
    report = critical_reachability_attach()
    assert report["attach_pct"] >= report["min_attach_pct"]


def test_js_ts_corpus_native_or_compose() -> None:
    report = js_ts_corpus_recall()
    assert report["samples"] >= 10
    if report.get("compose_required"):
        assert report["status"] == "compose_required"
    else:
        assert report["recall_pct"] >= report["min_recall_pct"]


def test_gate_ne1_report_passes() -> None:
    report = gate_ne1_report()
    assert report["gate_pass"] is True


def test_manifest_v6_recall_still_meets_ne1_gate() -> None:
    recall = manifest_recall()
    assert recall["recall_pct"] >= recall["min_recall_pct"]
