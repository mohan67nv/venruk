"""
SAST engine — Static Application Security Testing.

Detects security vulnerabilities using AST analysis and taint tracking.

Python files: full rule set (9 pattern rules + Phase 1 taint tracking)
JS/TS files:  tree-sitter rule set (8 JS-specific rules)
"""

from __future__ import annotations

import os

from codecto.core.models import Finding, ScanContext
from codecto.parsers.base import ParserProtocol
from codecto.parsers.python_ast import PythonAstParser
from codecto.parsers.tree_sitter_parser import TreeSitterParser
from codecto.plugins.base import BaseScannerPlugin
from codecto.utils.logger import get_logger

from .rules.hardcoded import check_hardcoded_credentials, check_weak_cryptography
from .rules.injection import (
    check_command_injection,
    check_insecure_deserialization,
    check_open_redirect,
    check_path_traversal,
    check_sql_injection,
    check_ssrf,
    check_xxe,
)
from .rules.injection_js import (
    check_js_command_injection,
    check_js_hardcoded_credentials,
    check_js_path_traversal,
    check_js_sql_injection,
    check_js_ssrf,
    check_js_weak_cryptography,
    check_js_xss,
)
from .taint import check_taint_flows

logger = get_logger(__name__)

_JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
_PY_EXTENSIONS = {".py", ".pyw"}


class SASTScanner(BaseScannerPlugin):
    """Static Application Security Testing — finds vulnerabilities in source code."""

    _name = "sast"
    _version = "0.2.0"
    _description = "Detects security vulnerabilities (OWASP Top 10) — Python + JavaScript/TypeScript"
    _categories = ["security"]
    _supported_languages = ["python", "javascript", "typescript"]

    def _get_parser(self, file_path: str) -> tuple[ParserProtocol | None, str]:
        """Return (parser, language) for the given file path."""
        ext = os.path.splitext(file_path)[1].lower()
        if ext in _PY_EXTENSIONS:
            return PythonAstParser(), "python"
        if ext in _JS_EXTENSIONS:
            try:
                return TreeSitterParser("javascript"), "javascript"
            except Exception as e:
                logger.debug("tree_sitter_js_unavailable", file=file_path, error=str(e))
                return None, "javascript"
        return None, "unknown"

    def scan(self, context: ScanContext) -> list[Finding]:
        """Run SAST analysis on source files."""
        findings: list[Finding] = []

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            parser, lang = self._get_parser(str(file_path))
            if not parser:
                continue

            try:
                with open(full_path, encoding="utf-8") as f:
                    content = f.read()

                root_node = parser.parse(content, str(file_path))

                if lang == "python":
                    findings.extend(_run_python_rules(parser, root_node, str(file_path), self._name))
                elif lang == "javascript":
                    findings.extend(_run_js_rules(root_node, str(file_path), self._name))

            except Exception as e:
                logger.warning("sast_file_error", file=str(file_path), error=str(e))

        logger.debug("sast_scan_complete", found=len(findings))
        return findings


# ── Rule runners ───────────────────────────────────────────────────────────

def _run_python_rules(parser, root_node, file_path: str, scanner_name: str) -> list[Finding]:
    """Run all Python SAST rules: pattern-matching + taint tracking."""
    f: list[Finding] = []
    f.extend(check_sql_injection(parser, root_node, file_path, scanner_name))
    f.extend(check_command_injection(parser, root_node, file_path, scanner_name))
    f.extend(check_path_traversal(parser, root_node, file_path, scanner_name))
    f.extend(check_ssrf(parser, root_node, file_path, scanner_name))
    f.extend(check_insecure_deserialization(parser, root_node, file_path, scanner_name))
    f.extend(check_xxe(parser, root_node, file_path, scanner_name))
    f.extend(check_open_redirect(parser, root_node, file_path, scanner_name))
    f.extend(check_hardcoded_credentials(parser, root_node, file_path, scanner_name))
    f.extend(check_weak_cryptography(parser, root_node, file_path, scanner_name))
    # Taint tracking Phase 1 — local single-function parameter→sink flows
    f.extend(check_taint_flows(parser, root_node, file_path, scanner_name))
    return f


def _run_js_rules(root_node, file_path: str, scanner_name: str) -> list[Finding]:
    """Run all JavaScript/TypeScript SAST rules."""
    f: list[Finding] = []
    f.extend(check_js_sql_injection(root_node, file_path, scanner_name))
    f.extend(check_js_command_injection(root_node, file_path, scanner_name))
    f.extend(check_js_path_traversal(root_node, file_path, scanner_name))
    f.extend(check_js_ssrf(root_node, file_path, scanner_name))
    f.extend(check_js_xss(root_node, file_path, scanner_name))
    f.extend(check_js_hardcoded_credentials(root_node, file_path, scanner_name))
    f.extend(check_js_weak_cryptography(root_node, file_path, scanner_name))
    return f

