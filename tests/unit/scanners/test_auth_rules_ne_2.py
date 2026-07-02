"""NE-2 — CC-AUTH-* rules and auth corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rule_context import build_context
from venruk.scanners.sast.rules.auth_access import auth_rule_ids, check_auth_access
from venruk.scanners.sast.corpus_runner import rule_ids_for_source
from tests.benchmark.scanner.metrics import auth_corpus_recall, auth_fp_panel_summary

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
AUTH_MANIFEST = Path("tests/benchmark/scanner/auth_manifest.json")


def _auth_rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    ids = {f.rule_id for f in check_auth_access(root, str(path), "test", ctx)}
    return ids


def test_auth_rule_count_at_least_ten() -> None:
    assert len(auth_rule_ids()) >= 10


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("auth_idor/flask_post_no_auth.py", "CC-AUTH-001"),
        ("auth_idor/fastapi_delete_open.py", "CC-AUTH-002"),
        ("auth_idor/flask_orm_get_idor.py", "CC-AUTH-003"),
        ("auth_idor/django_objects_get.py", "CC-AUTH-004"),
        ("auth_idor/sqlalchemy_filter_idor.py", "CC-AUTH-005"),
        ("broken_access/flask_admin_open.py", "CC-AUTH-006"),
        ("auth_idor/django_post_no_login.py", "CC-AUTH-008"),
        ("auth_idor/cookie_no_httponly.py", "CC-AUTH-009"),
        ("auth_idor/cookie_no_secure.py", "CC-AUTH-010"),
    ],
)
def test_auth_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = _auth_rules(sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_auth_corpus_recall_meets_ne2_gate() -> None:
    report = auth_corpus_recall()
    assert report["samples"] >= 12
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_auth_fp_panel_quiet() -> None:
    fp = auth_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(AUTH_MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_auth_manifest_samples(file_name: str) -> None:
    manifest = json.loads(AUTH_MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_source(path.read_text(encoding="utf-8"), str(path))
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        auth_hits = {r for r in found if r.startswith("CC-AUTH")}
        assert not auth_hits
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"


def test_critical_auth_findings_have_reachability_hook() -> None:
    path = CORPUS / "auth_idor/flask_post_no_auth.py"
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    findings = check_auth_access(root, str(path), "test", ctx)
    critical = [f for f in findings if f.rule_id == "CC-AUTH-001"]
    assert critical
    assert critical[0].metadata.get("reachability_hook") is True
