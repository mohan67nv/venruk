"""NE-7 — JS/TS corpus rules."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.benchmark.scanner.metrics import js_ts_corpus_recall
from venruk.scanners.sast.corpus_runner import rule_ids_for_corpus_path

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
MANIFEST = Path("tests/benchmark/scanner/js_manifest.json")


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("js/express_post_no_auth.js", "CC-AUTH-JS-001"),
        ("js/jwt_verify_false.js", "CC-AUTH-JS-002"),
        ("js/admin_route_open.js", "CC-AUTH-JS-003"),
        ("js/idor_findone.js", "CC-AUTH-JS-004"),
        ("js/sql_template.js", "CC-JS-001"),
        ("js/exec_dynamic.js", "CC-JS-002"),
        ("js/fs_readfile.js", "CC-JS-004"),
        ("js/innerhtml_xss.js", "CC-JS-006"),
        ("js/hardcoded_key.js", "CC-JS-007"),
        ("js/fetch_ssrf.js", "CC-JS-005"),
    ],
)
def test_js_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = rule_ids_for_corpus_path(CORPUS / sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_js_corpus_recall_meets_ne7_gate() -> None:
    report = js_ts_corpus_recall()
    assert report["samples"] >= 10
    assert report["recall_pct"] >= report["min_recall_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_js_manifest_samples(file_name: str) -> None:
    manifest = json.loads(MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_corpus_path(path)
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        hits = {r for r in found if r.startswith(("CC-JS", "CC-AUTH-JS"))}
        assert not hits
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
