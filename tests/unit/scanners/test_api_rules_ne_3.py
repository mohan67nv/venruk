"""NE-3 — CC-API-* rules and API corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rule_context import build_context
from venruk.scanners.sast.rules.api_security import api_rule_ids, check_api_security
from venruk.scanners.sast.corpus_runner import rule_ids_for_source
from tests.benchmark.scanner.metrics import api_corpus_recall, api_fp_panel_summary

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
API_MANIFEST = Path("tests/benchmark/scanner/api_manifest.json")


def _api_rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_api_security(root, str(path), "test", ctx)}


def test_api_rule_count_at_least_eight() -> None:
    assert len(api_rule_ids()) >= 8


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("api_security/mass_assign_flask.py", "CC-API-001"),
        ("api_security/mass_assign_orm.py", "CC-API-002"),
        ("api_security/no_rate_limit_admin.py", "CC-API-003"),
        ("api_security/no_rate_limit_post.py", "CC-API-004"),
        ("api_security/orm_jsonify_leak.py", "CC-API-005"),
        ("api_security/sensitive_dict_response.py", "CC-API-006"),
        ("api_security/drf_api_view_open.py", "CC-API-007"),
        ("api_security/drf_fields_all.py", "CC-API-008"),
    ],
)
def test_api_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = _api_rules(sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_api_corpus_recall_meets_ne3_gate() -> None:
    report = api_corpus_recall()
    assert report["samples"] >= 8
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_api_fp_panel_quiet() -> None:
    fp = api_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(API_MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_api_manifest_samples(file_name: str) -> None:
    manifest = json.loads(API_MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_source(path.read_text(encoding="utf-8"), str(path))
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        api_hits = {r for r in found if r.startswith("CC-API")}
        assert not api_hits
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
