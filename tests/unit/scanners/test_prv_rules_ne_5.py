"""NE-5 — CC-PRV-* expanded rules and privacy corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rule_context import build_context
from venruk.scanners.sast.rules.privacy import check_privacy, prv_rule_ids
from venruk.scanners.sast.corpus_runner import rule_ids_for_source
from tests.benchmark.scanner.metrics import privacy_corpus_recall, privacy_fp_panel_summary

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
MANIFEST = Path("tests/benchmark/scanner/privacy_manifest.json")


def _prv_rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_privacy(root, str(path), "test", ctx)}


def test_prv_rule_count_at_least_ten() -> None:
    assert len(prv_rule_ids()) >= 10


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("pii_email_in_log.py", "CC-PRV-001"),
        ("pii_ssn_in_log.py", "CC-PRV-002"),
        ("privacy/passport_in_log.py", "CC-PRV-003"),
        ("privacy/credit_card_in_log.py", "CC-PRV-004"),
        ("privacy/request_body_in_log.py", "CC-PRV-005"),
        ("privacy/print_pii.py", "CC-PRV-006"),
        ("privacy/segment_track_email.py", "CC-PRV-007"),
        ("privacy/mixpanel_identify_ssn.py", "CC-PRV-008"),
        ("privacy/export_ssn_response.py", "CC-PRV-009"),
        ("privacy/csv_export_password_col.py", "CC-PRV-010"),
    ],
)
def test_prv_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = _prv_rules(sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_privacy_corpus_recall_meets_ne5_gate() -> None:
    report = privacy_corpus_recall()
    assert report["samples"] >= 10
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_privacy_fp_panel_quiet() -> None:
    fp = privacy_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_privacy_manifest_samples(file_name: str) -> None:
    manifest = json.loads(MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_source(path.read_text(encoding="utf-8"), str(path))
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        assert not {r for r in found if r.startswith("CC-PRV")}
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
