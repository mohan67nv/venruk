"""NE-1 unit tests — CC-HDR-* header injection rules."""

from __future__ import annotations

from pathlib import Path

from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rules.header_injection import check_header_injection
from venruk.scanners.sast.rule_context import build_context

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")


def _rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_header_injection(root, str(path), "test", ctx)}


def test_hdr_001_response_headers_assignment() -> None:
    assert "CC-HDR-001" in _rules("header_injection_response.py")


def test_hdr_002_add_header_location() -> None:
    assert "CC-HDR-002" in _rules("header_injection_add_header.py")


def test_hdr_003_set_cookie_user_value() -> None:
    assert "CC-HDR-003" in _rules("header_injection_set_cookie.py")


def test_hdr_004_response_headers_dict() -> None:
    assert "CC-HDR-004" in _rules("header_injection_response_dict.py")


def test_hdr_safe_static_headers_no_finding() -> None:
    assert not _rules("safe_static_headers.py")
