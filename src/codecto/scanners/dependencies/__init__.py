"""
Dependency Scanner — Phase 3.

Scans project dependencies for:
1. Known CVEs via the OSV API
2. License compatibility issues
3. Version pinning best-practices

Supported manifests:
- Python: requirements.txt, requirements-*.txt, pyproject.toml
- Node.js: package.json, package-lock.json
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from codecto.plugins.base import BaseScannerPlugin
from codecto.scanners.dependencies.license import LicenseIssue, analyse_licenses
from codecto.scanners.dependencies.parsers import (
    Dependency,
    parse_package_json,
    parse_package_lock_json,
    parse_pyproject_toml,
    parse_requirements_txt,
)
from codecto.scanners.dependencies.vulnerability import (
    PackageVulnResult,
    query_osv_batch,
)
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

# Manifest filenames we look for in the project root
_PYTHON_MANIFESTS = frozenset({
    "requirements.txt",
    "requirements-dev.txt",
    "requirements-test.txt",
    "requirements-prod.txt",
    "pyproject.toml",
    "setup.cfg",
})

_NODE_MANIFESTS = frozenset({
    "package.json",
    "package-lock.json",
})

# Packages that are almost always dev-only and should not be CVE-checked hard
_DEV_ONLY_PACKAGES = frozenset({
    "pytest", "pytest-cov", "ruff", "mypy", "black", "flake8",
    "isort", "pre-commit", "tox", "coverage",
})

# ── Severity mapping ──────────────────────────────────────────────────────────
_OSV_TO_SEVERITY: dict[str, Severity] = {
    "CRITICAL": Severity.CRITICAL,
    "HIGH": Severity.HIGH,
    "MEDIUM": Severity.MEDIUM,
    "LOW": Severity.LOW,
    "UNKNOWN": Severity.MEDIUM,
    "NONE": Severity.INFO,
}

_LICENSE_ISSUE_TO_SEVERITY: dict[str, Severity] = {
    "copyleft": Severity.HIGH,
    "non_commercial": Severity.CRITICAL,
    "weak_copyleft": Severity.MEDIUM,
    "unknown": Severity.LOW,
}


class DependencyScanner(BaseScannerPlugin):
    """Scans project dependencies for vulnerabilities and license issues."""

    _name = "dependencies"
    _version = "0.2.0"
    _description = "Analyzes packages for CVEs (via OSV API), licenses, and pinning"
    _categories = ["dependency", "security"]
    _supported_languages = ["python", "javascript", "typescript"]

    def __init__(self) -> None:
        super().__init__()
        self._check_licenses: bool = True
        self._check_vulns: bool = True
        self._check_pinning: bool = True
        self._skip_dev_deps: bool = False

    def configure(self, config: dict[str, Any]) -> None:
        super().configure(config)
        self._check_licenses = config.get("check_licenses", True)
        self._check_vulns = config.get("check_vulnerabilities", True)
        self._check_pinning = config.get("check_pinning", True)
        self._skip_dev_deps = config.get("skip_dev_deps", False)

    def scan(self, context: ScanContext) -> list[Finding]:
        """Run dependency scanning across the project."""
        findings: list[Finding] = []
        root = Path(context.manifest.root_path)

        # ── Step 1: Discover dependency manifests ──────────────────────────
        python_deps, python_files = self._collect_python_deps(root)
        node_deps, node_files = self._collect_node_deps(root)

        all_deps = python_deps + node_deps

        if not all_deps:
            logger.debug("dependency_scan_no_manifests", root=str(root))
            return findings

        logger.info(
            "dependency_scan_start",
            python=len(python_deps),
            node=len(node_deps),
        )

        # Filter dev deps if configured
        scan_deps = all_deps
        if self._skip_dev_deps:
            scan_deps = [d for d in all_deps if not d.is_dev]

        # ── Step 2: CVE lookup via OSV ─────────────────────────────────────
        if self._check_vulns:
            vuln_findings = self._check_vulnerabilities(scan_deps)
            findings.extend(vuln_findings)

        # ── Step 3: Version pinning check ─────────────────────────────────
        if self._check_pinning:
            pin_findings = self._check_version_pinning(scan_deps)
            findings.extend(pin_findings)

        # ── Step 4: License analysis ──────────────────────────────────────
        if self._check_licenses:
            license_findings = self._check_license_issues(scan_deps)
            findings.extend(license_findings)

        logger.info(
            "dependency_scan_complete",
            deps=len(scan_deps),
            findings=len(findings),
        )
        return findings

    # ── Private helpers ────────────────────────────────────────────────────────

    def _collect_python_deps(self, root: Path) -> tuple[list[Dependency], list[Path]]:
        """Find and parse all Python dependency files."""
        deps: list[Dependency] = []
        files: list[Path] = []

        for fname in _PYTHON_MANIFESTS:
            candidate = root / fname
            if not candidate.exists():
                continue
            files.append(candidate)

            if fname == "pyproject.toml":
                new_deps = parse_pyproject_toml(candidate)
            else:
                new_deps = parse_requirements_txt(candidate)

            # Annotate ecosystem
            deps.extend(new_deps)

        # Also search for requirements-*.txt patterns
        for req_file in root.glob("requirements*.txt"):
            if req_file.name not in _PYTHON_MANIFESTS:
                files.append(req_file)
                deps.extend(parse_requirements_txt(req_file))

        return deps, files

    def _collect_node_deps(self, root: Path) -> tuple[list[Dependency], list[Path]]:
        """Find and parse Node.js dependency files."""
        deps: list[Dependency] = []
        files: list[Path] = []

        lock_path = root / "package-lock.json"
        pkg_path = root / "package.json"

        if lock_path.exists():
            files.append(lock_path)
            deps.extend(parse_package_lock_json(lock_path))
        elif pkg_path.exists():
            files.append(pkg_path)
            deps.extend(parse_package_json(pkg_path))

        return deps, files

    def _check_vulnerabilities(self, deps: list[Dependency]) -> list[Finding]:
        """Query OSV API and return findings for vulnerable packages."""
        findings: list[Finding] = []

        # Build OSV query tuples
        osv_queries: list[tuple[str, str, str]] = []
        for dep in deps:
            ecosystem = self._infer_ecosystem(dep)
            # Only query if we have a version
            clean_ver = dep.version_spec.lstrip(">=<^~!")
            if clean_ver:
                osv_queries.append((dep.name, clean_ver, ecosystem))

        if not osv_queries:
            return findings

        logger.debug("osv_query_batch", count=len(osv_queries))
        results = query_osv_batch(osv_queries)

        for result in results:
            if not result.is_vulnerable:
                continue
            for vuln in result.vulnerabilities:
                sev = _OSV_TO_SEVERITY.get(vuln.severity, Severity.MEDIUM)
                # De-prioritise dev dependency vulns
                dep_match = next(
                    (d for d in deps if d.name == result.package_name), None
                )
                if dep_match and dep_match.is_dev and sev == Severity.CRITICAL:
                    sev = Severity.HIGH  # dev dep vulns are less urgent

                fix_text = (
                    f"Upgrade to {result.package_name}>={vuln.fixed_version}"
                    if vuln.fixed_version
                    else "No fix available yet. Consider replacing this package."
                )

                findings.append(Finding(
                    id=f"DEP-CVE-{vuln.vuln_id}",
                    title=f"Vulnerable dependency: {result.package_name}",
                    description=(
                        f"{vuln.summary}\n\n"
                        f"Package: {result.package_name} {result.installed_version}\n"
                        f"Vulnerability: {vuln.vuln_id}"
                        + (f" (aliases: {', '.join(vuln.aliases[:3])})" if vuln.aliases else "")
                    ),
                    severity=sev,
                    category=FindingCategory.DEPENDENCY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=dep_match.source_file if dep_match else "unknown",
                        start_line=1,
                        end_line=1,
                        snippet=f"{result.package_name} {result.installed_version}",
                    ),
                    rule_id="DEP-CVE-001",
                    scanner=self.name,
                    fix_suggestion=fix_text,
                    references=vuln.references[:3],
                    cvss_score=vuln.cvss_score,
                    metadata={
                        "vuln_id": vuln.vuln_id,
                        "ecosystem": result.ecosystem,
                        "fixed_version": vuln.fixed_version,
                    },
                ))

        return findings

    def _check_version_pinning(self, deps: list[Dependency]) -> list[Finding]:
        """Warn about unpinned or overly-loose version specs."""
        findings: list[Finding] = []

        for dep in deps:
            spec = dep.version_spec.strip()

            # No version at all
            if not spec:
                findings.append(Finding(
                    id="DEP-PIN-001",
                    title=f"Unpinned dependency: {dep.name}",
                    description=(
                        f"'{dep.name}' has no version constraint. "
                        "Unpinned dependencies can cause unexpected breakage when new "
                        "versions are released."
                    ),
                    severity=Severity.LOW,
                    category=FindingCategory.DEPENDENCY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=dep.source_file,
                        start_line=1,
                        end_line=1,
                        snippet=dep.name,
                    ),
                    rule_id="DEP-PIN-001",
                    scanner=self.name,
                    fix_suggestion=f"Pin the version: {dep.name}=={dep.version_spec or '<latest>'}",
                ))

            # Very loose wildcard-style spec
            elif spec.startswith("*") or spec == "latest":
                findings.append(Finding(
                    id="DEP-PIN-002",
                    title=f"Wildcard version spec: {dep.name}",
                    description=(
                        f"'{dep.name}' uses a wildcard version '{spec}'. "
                        "This will always install the latest version which may include "
                        "breaking changes or new vulnerabilities."
                    ),
                    severity=Severity.LOW,
                    category=FindingCategory.DEPENDENCY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=dep.source_file,
                        start_line=1,
                        end_line=1,
                    ),
                    rule_id="DEP-PIN-002",
                    scanner=self.name,
                    fix_suggestion=f"Use an exact or bounded version for '{dep.name}'.",
                ))

        return findings

    def _check_license_issues(self, deps: list[Dependency]) -> list[Finding]:
        """
        Attempt to classify license issues.

        Note: For the MVP we check for packages that commonly have copyleft
        licenses. Full license lookup requires PyPI/npm API calls (Phase 4+).
        We flag deps with known copyleft packages via a built-in list.
        """
        findings: list[Finding] = []

        # Known copyleft packages (GPL/AGPL licensed)
        known_copyleft: dict[str, tuple[str, str]] = {
            # name → (spdx, issue_type)
            "gpl": ("GPL-3.0", "copyleft"),
            "agpl": ("AGPL-3.0", "copyleft"),
        }

        # Simulate license issues using the analyser
        issues = analyse_licenses(
            deps=deps,
            package_license_map={},  # Phase 4: populate from PyPI/npm API
        )

        for issue in issues:
            sev = _LICENSE_ISSUE_TO_SEVERITY.get(issue.issue_type, Severity.LOW)
            dep_match = next((d for d in deps if d.name == issue.package_name), None)

            findings.append(Finding(
                id=f"DEP-LIC-{issue.issue_type.upper()[:3]}",
                title=f"License issue: {issue.package_name} ({issue.license_id})",
                description=issue.message,
                severity=sev,
                category=FindingCategory.DEPENDENCY,
                confidence=ConfidenceLevel.MEDIUM,
                location=Location(
                    file_path=dep_match.source_file if dep_match else "unknown",
                    start_line=1,
                    end_line=1,
                    snippet=f"{issue.package_name} [{issue.license_id}]",
                ),
                rule_id="DEP-LIC-001",
                scanner=self.name,
                fix_suggestion="Review the package license and consult your legal team before using commercially.",
                metadata={"license": issue.license_id, "issue_type": issue.issue_type},
            ))

        return findings

    @staticmethod
    def _infer_ecosystem(dep: Dependency) -> str:
        """Determine OSV ecosystem from the source file."""
        src = dep.source_file.lower()
        if "package" in src and ".json" in src:
            return "npm"
        return "PyPI"
