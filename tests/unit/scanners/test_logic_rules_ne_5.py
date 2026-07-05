"""NE-5 — CC-LOGIC-* rules, hints, and logic corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rule_context import build_context
from venruk.scanners.sast.rules.logic_flaws import check_logic_flaws, logic_rule_ids
from venruk.scanners.sast.corpus_runner import rule_ids_for_source
from venruk.intelligence.logic_hints import logic_hints_for_findings, pilot_pattern_count
from tests.benchmark.scanner.metrics import logic_corpus_recall

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
MANIFEST = Path("tests/benchmark/scanner/logic_manifest.json")


def _logic_rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_logic_flaws(root, str(path), "test", ctx)}


def test_logic_rule_count_at_least_six() -> None:
    assert len(logic_rule_ids()) >= 6


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("logic_flaws/toctou_exists_open.py", "CC-LOGIC-001"),
        ("logic_flaws/temp_file_delete_false.py", "CC-LOGIC-002"),
        ("logic_flaws/global_flag_race.py", "CC-LOGIC-003"),
        ("logic_flaws/singleton_no_lock.py", "CC-LOGIC-004"),
        ("logic_flaws/shared_state_mutation.py", "CC-LOGIC-005"),
        ("logic_flaws/counter_increment_race.py", "CC-LOGIC-006"),
    ],
)
def test_logic_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = _logic_rules(sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_logic_corpus_recall_meets_ne5_gate() -> None:
    report = logic_corpus_recall()
    assert report["samples"] >= 6
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_logic_hints_cover_three_plus_patterns() -> None:
    from venruk.scanners.sast.corpus_runner import run_python_corpus_sast

    findings = []
    for path in (CORPUS / "logic_flaws").glob("*.py"):
        findings.extend(run_python_corpus_sast(path.read_text(encoding="utf-8"), str(path)))
    assert pilot_pattern_count(findings) >= 3
    hints = logic_hints_for_findings(findings)
    assert len(hints) >= 3


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_logic_manifest_samples(file_name: str) -> None:
    manifest = json.loads(MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_source(path.read_text(encoding="utf-8"), str(path))
    expected = set(entry["expected_rule_ids"])
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
