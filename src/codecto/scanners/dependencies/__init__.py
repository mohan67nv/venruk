"""
Dependency scanner — analyzes packages for CVEs, licenses, and abandonment.
"""

from __future__ import annotations

from codecto.core.models import Finding, ScanContext
from codecto.plugins.base import BaseScannerPlugin
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class DependencyScanner(BaseScannerPlugin):
    """Scans project dependencies for vulnerabilities and license issues."""

    _name = "dependencies"
    _version = "0.1.0"
    _description = "Analyzes packages for CVEs, licenses, and abandonment"
    _categories = ["dependency", "security"]
    _supported_languages = ["python", "javascript", "typescript", "go", "rust"]

    def scan(self, context: ScanContext) -> list[Finding]:
        """Scan dependencies for known vulnerabilities."""
        findings: list[Finding] = []

        # TODO: Phase 4 — Implement full dependency scanning
        # - Parse requirements.txt, pyproject.toml, package.json, go.mod
        # - OSV API integration for CVE lookup
        # - License analysis (SPDX)
        # - Abandoned package detection
        # - SBOM generation (CycloneDX)

        logger.debug("dependency_scan_placeholder")
        return findings
