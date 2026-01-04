"""
SAST engine — Static Application Security Testing.

Detects security vulnerabilities using AST analysis and taint tracking.
"""

from __future__ import annotations

from codecto.core.models import Finding, ScanContext
from codecto.plugins.base import BaseScannerPlugin
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class SASTScanner(BaseScannerPlugin):
    """Static Application Security Testing — finds vulnerabilities in source code."""

    _name = "sast"
    _version = "0.1.0"
    _description = "Detects security vulnerabilities (OWASP Top 10)"
    _categories = ["security"]
    _supported_languages = ["python", "javascript", "typescript"]

    def scan(self, context: ScanContext) -> list[Finding]:
        """Run SAST analysis on source files."""
        findings: list[Finding] = []

        # TODO: Phase 4 — Implement full SAST engine
        # - Python AST analyzer
        # - Taint tracking (source → sink)
        # - SQL injection, command injection, path traversal, SSRF
        # - Weak crypto, insecure deserialization
        # - OWASP Top 10 rules

        logger.debug("sast_scan_placeholder", files=len(context.manifest.source_files))
        return findings
