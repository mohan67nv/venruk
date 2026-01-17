"""
SAST engine — Static Application Security Testing.

Detects security vulnerabilities using AST analysis and taint tracking.
"""

from __future__ import annotations

import os

from codecto.core.models import Finding, ScanContext
from codecto.parsers.base import ParserProtocol
from codecto.parsers.python_ast import PythonAstParser
from codecto.parsers.tree_sitter_parser import TreeSitterParser
from codecto.plugins.base import BaseScannerPlugin
from codecto.utils.logger import get_logger

from .rules.hardcoded import check_hardcoded_credentials
from .rules.injection import check_command_injection, check_sql_injection

logger = get_logger(__name__)


class SASTScanner(BaseScannerPlugin):
    """Static Application Security Testing — finds vulnerabilities in source code."""

    _name = "sast"
    _version = "0.1.0"
    _description = "Detects security vulnerabilities (OWASP Top 10)"
    _categories = ["security"]
    _supported_languages = ["python", "javascript"]

    def _get_parser(self, file_path: str) -> ParserProtocol | None:
        if file_path.endswith(".py"):
            try:
                # Try tree-sitter first
                return TreeSitterParser("python")
            except Exception as e:
                logger.debug(f"Failed to load tree-sitter for {file_path}, falling back to ast: {e}")
                return PythonAstParser()
        elif file_path.endswith(".js") or file_path.endswith(".jsx"):
            try:
                return TreeSitterParser("javascript")
            except Exception as e:
                logger.debug(f"Failed to load tree-sitter for javascript for {file_path}: {e}")
                return None
        return None

    def scan(self, context: ScanContext) -> list[Finding]:
        """Run SAST analysis on source files."""
        findings: list[Finding] = []

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            parser = self._get_parser(str(file_path))
            if not parser:
                continue

            try:
                with open(full_path, encoding="utf-8") as f:
                    content = f.read()

                root_node = parser.parse(content, str(file_path))

                # Run AST-based SAST rules
                findings.extend(check_sql_injection(parser, root_node, str(file_path), self._name))
                findings.extend(check_command_injection(parser, root_node, str(file_path), self._name))
                findings.extend(check_hardcoded_credentials(parser, root_node, str(file_path), self._name))

            except Exception as e:
                logger.warning(f"Error scanning {file_path} for SAST vulnerabilities: {e}")

        logger.debug(f"sast_scan_complete found={len(findings)}")
        return findings

