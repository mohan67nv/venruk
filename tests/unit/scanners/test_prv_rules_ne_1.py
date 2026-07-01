"""NE-1 unit tests — CC-PRV-* privacy starter rules."""

from __future__ import annotations

from pathlib import Path

from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rules.privacy import check_pii_in_logs
from venruk.scanners.sast.rule_context import build_context

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")


def _rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_pii_in_logs(root, str(path), "test", ctx)}


def test_prv_001_email_in_log() -> None:
    assert "CC-PRV-001" in _rules("pii_email_in_log.py")


def test_prv_002_ssn_in_log() -> None:
    assert "CC-PRV-002" in _rules("pii_ssn_in_log.py")


def test_prv_safe_static_log_no_finding() -> None:
    assert not _rules("safe_static_log.py")
