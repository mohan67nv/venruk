"""Shared test fixtures for CodeCTO."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanContext,
    ScanMode,
    Severity,
)
from codecto.plugins.registry import PluginRegistry, reset_registry


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory with sample files."""
    # Python files
    py_dir = tmp_path / "src"
    py_dir.mkdir()

    (py_dir / "app.py").write_text(
        "from flask import Flask\n\napp = Flask(__name__)\n\n"
        "@app.route('/')\ndef index():\n    return 'Hello World'\n"
    )
    (py_dir / "utils.py").write_text(
        "import os\n\ndef get_config():\n    return os.environ.get('CONFIG', 'default')\n"
    )

    # Config files
    (tmp_path / "requirements.txt").write_text("flask==3.0.0\nrequests==2.32.0\n")
    (tmp_path / ".env").write_text("DEBUG=true\nSECRET_KEY=changeme\n")

    return tmp_path


@pytest.fixture
def sample_manifest(tmp_project: Path) -> ProjectManifest:
    """Create a sample ProjectManifest."""
    return ProjectManifest(
        root_path=str(tmp_project),
        languages={"python": 85.0, "javascript": 15.0},
        frameworks=["flask"],
        package_managers=["pip"],
        file_count=4,
        line_count=100,
        source_files=["src/app.py", "src/utils.py"],
        config_files=[".env", "requirements.txt"],
    )


@pytest.fixture
def sample_context(sample_manifest: ProjectManifest) -> ScanContext:
    """Create a sample ScanContext."""
    return ScanContext(
        manifest=sample_manifest,
        config={},
        scan_mode=ScanMode.QUICK,
    )


@pytest.fixture
def sample_findings() -> list[Finding]:
    """Create a list of sample findings for testing scoring."""
    return [
        Finding(
            id="SEC-001",
            title="Hardcoded AWS Access Key",
            description="AWS access key found in source code.",
            severity=Severity.CRITICAL,
            category=FindingCategory.SECRET,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/config.py", start_line=42, end_line=42),
            rule_id="secrets-aws-key",
            scanner="secrets",
            cwe_id="CWE-798",
        ),
        Finding(
            id="SEC-002",
            title="SQL Injection",
            description="User input concatenated into SQL query.",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/db.py", start_line=88, end_line=90),
            rule_id="sast-sql-injection",
            scanner="sast",
            cwe_id="CWE-89",
            owasp_id="A03:2021",
        ),
        Finding(
            id="QUA-001",
            title="Function too complex",
            description="Cyclomatic complexity of 28 exceeds threshold of 15.",
            severity=Severity.MEDIUM,
            category=FindingCategory.QUALITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/handlers.py", start_line=120, end_line=200),
            rule_id="quality-complexity",
            scanner="quality",
        ),
        Finding(
            id="DEP-001",
            title="CVE-2024-1234 in requests",
            description="Known vulnerability in requests 2.31.0.",
            severity=Severity.HIGH,
            category=FindingCategory.DEPENDENCY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="requirements.txt", start_line=8, end_line=8),
            rule_id="dep-cve",
            scanner="dependencies",
            cvss_score=7.5,
        ),
        Finding(
            id="QUA-002",
            title="Unused import 'os'",
            description="The import 'os' is not used in this module.",
            severity=Severity.LOW,
            category=FindingCategory.QUALITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/utils.py", start_line=1, end_line=1),
            rule_id="quality-unused-import",
            scanner="quality",
        ),
        Finding(
            id="ARCH-001",
            title="Circular dependency detected",
            description="Circular import between module_a and module_b.",
            severity=Severity.MEDIUM,
            category=FindingCategory.ARCHITECTURE,
            confidence=ConfidenceLevel.MEDIUM,
            location=Location(file_path="src/module_a.py", start_line=1, end_line=1),
            rule_id="arch-circular-dep",
            scanner="architecture",
        ),
    ]


@pytest.fixture
def clean_registry() -> PluginRegistry:
    """Provide a clean plugin registry (isolated from global state)."""
    reset_registry()
    return PluginRegistry()
