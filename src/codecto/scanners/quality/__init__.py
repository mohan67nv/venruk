"""
Quality analyzer — measures code complexity, duplication, and dead code.
"""

from __future__ import annotations

import os
from typing import Any

from codecto.core.models import Finding, ScanContext
from codecto.parsers.base import ParserProtocol
from codecto.parsers.python_ast import PythonAstParser
from codecto.parsers.tree_sitter_parser import TreeSitterParser
from codecto.plugins.base import BaseScannerPlugin
from codecto.utils.logger import get_logger

from .complexity import check_complexity
from .dead_code import check_dead_code
from .duplication import check_duplication

logger = get_logger(__name__)


class QualityScanner(BaseScannerPlugin):
    """Analyzes code quality metrics — complexity, duplication, dead code."""

    _name = "quality"
    _version = "0.1.0"
    _description = "Measures code complexity, dead code, and duplication"
    _categories = ["quality"]
    _supported_languages = ["python"] # MVP

    def _get_parser(self, file_path: str) -> ParserProtocol | None:
        if file_path.endswith(".py"):
            try:
                # Try tree-sitter first
                return TreeSitterParser("python")
            except Exception as e:
                logger.debug(f"Failed to load tree-sitter for {file_path}, falling back to ast: {e}")
                return PythonAstParser()
        return None

    def scan(self, context: ScanContext) -> list[Finding]:
        """Analyze code quality metrics."""
        findings: list[Finding] = []
        file_contents: dict[str, str] = {}

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            parser = self._get_parser(str(file_path))
            if not parser:
                continue

            try:
                with open(full_path, encoding="utf-8") as f:
                    content = f.read()

                file_contents[str(file_path)] = content
                root_node = parser.parse(content, str(file_path))

                config = context.config.get("quality", {})
                
                # Run length checks
                from .length import check_length
                findings.extend(check_length(parser, root_node, str(file_path), self._name, config))

                # Run complexity checks (which will include Cognitive Complexity and MI)
                findings.extend(check_complexity(parser, root_node, str(file_path), self._name, config))

                # Run dead code checks
                findings.extend(check_dead_code(parser, root_node, str(file_path), self._name))

            except Exception as e:
                logger.warning(f"Error scanning {file_path} for quality: {e}")

        # Run duplication detection across all read files
        findings.extend(check_duplication(file_contents, self._name, context.config.get("quality", {})))

        logger.debug(f"quality_scan_complete found={len(findings)}")
        return findings

