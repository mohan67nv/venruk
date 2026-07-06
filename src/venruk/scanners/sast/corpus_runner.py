"""Production-parity SAST runner for OWASP benchmark corpus (NE-1 harness v2)."""

from __future__ import annotations

import os
from pathlib import Path

from venruk.core.models import Finding
from venruk.parsers.python_ast import PythonAstParser
from venruk.parsers.tree_sitter_parser import TreeSitterParser
from venruk.scanners.sast import _run_js_rules, _run_python_rules

_JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
_INFRA_EXTENSIONS = {".yaml", ".yml", ".tf", ".conf"}


def run_python_corpus_sast(source: str, file_path: str, *, scanner_name: str = "corpus") -> list[Finding]:
    """Run the same Python rule set as SASTScanner production path."""
    parser = PythonAstParser()
    root = parser.parse(source, file_path)
    return _run_python_rules(root, file_path, scanner_name)


def run_js_corpus_sast(source: str, file_path: str, *, scanner_name: str = "corpus") -> list[Finding]:
    """Run the same JS/TS rule set as SASTScanner production path."""
    parser = TreeSitterParser("javascript")
    root = parser.parse(source, file_path)
    return _run_js_rules(root, file_path, scanner_name)


def rule_ids_for_source(source: str, file_path: str) -> set[str]:
    ext = os.path.splitext(file_path)[1].lower()
    if ext in _JS_EXTENSIONS:
        try:
            return {f.rule_id for f in run_js_corpus_sast(source, file_path)}
        except Exception:
            return set()
    return {f.rule_id for f in run_python_corpus_sast(source, file_path)}


def rule_ids_for_corpus_path(path: Path) -> set[str]:
    """Return rule IDs for any benchmark corpus file (Python, JS, infra)."""
    name = path.name.lower()
    if "dockerfile" in name or path.suffix.lower() in _INFRA_EXTENSIONS:
        from tests.benchmark.scanner.infra_corpus_runner import rule_ids_for_infra_file

        return rule_ids_for_infra_file(path)
    source = path.read_text(encoding="utf-8")
    return rule_ids_for_source(source, str(path))
