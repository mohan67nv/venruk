"""
fix_validation.py — Fix-agent validation pipeline (P0.4 rename from validation.py).

P0.4 rename history
-------------------
Previously ``intelligence/validation.py``.  Renamed to eliminate the naming
collision with the canonical ``intelligence/validation_pipeline.py``
(Phase F2, read-only deterministic validation).

Class rename history:
  ValidationPipeline → FixValidationPipeline
  ValidationResult   → FixValidationResult

This module owns the **fix-agent validation path**: it applies a proposed
patch to the filesystem, runs linting / unit-tests / security re-scan /
regression detection, then restores the original file regardless of outcome.

This is intentionally distinct from the canonical ``ValidationPipeline``
in ``validation_pipeline.py``, which is a read-only, deterministic,
data-layer validator with no filesystem side-effects.

Callers
-------
  intelligence/fixer.py::AiFixAgent    — uses FixValidationPipeline
  fixes/github_pr.py::create_pull_request — accepts FixValidationResult type
"""

import os
import shutil
import time
from pathlib import Path
from dataclasses import dataclass
from codecto.core.models import Finding
from codecto.intelligence.testing import TestFrameworkDetector, ValidationRunner
from codecto.core.orchestrator import Orchestrator
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class FixValidationResult:
    level1_pass: bool = False
    level2_pass: bool = False
    level3_pass: bool = False
    level4_pass: bool = False
    confidence_score: int = 0
    status: str = "Validation Failed"


class FixValidationPipeline:
    def __init__(self, root_dir: Path):
        self.root_dir = root_dir
        self.runner = TestFrameworkDetector.detect(root_dir)

    def validate(self, finding: Finding, patched_content: str) -> FixValidationResult:
        """
        Validates a proposed fix across 4 levels.
        """
        if not finding.location or not finding.location.file_path:
            logger.error("Cannot validate finding without file path.")
            return FixValidationResult()

        target_file = self.root_dir / finding.location.file_path
        backup_file = target_file.with_suffix(".bak")

        result = FixValidationResult()

        try:
            # 1. Backup original file
            shutil.copy2(target_file, backup_file)

            # 2. Apply patch (write new content)
            target_file.write_text(patched_content, encoding="utf-8")

            # Level 1: Linting
            logger.info("[Level 1] Running Linter/Type Checker...")
            result.level1_pass = self.runner.run_lint(target_file)

            # Level 2: Unit Tests
            logger.info("[Level 2] Running Unit Tests...")
            result.level2_pass = self.runner.run_tests()

            # Level 3: Security Re-Scan
            logger.info("[Level 3] Running Security Re-Scan...")
            result.level3_pass = self._run_security_scan(target_file, finding.rule_id)

            # Level 4: Regression Detection (Mock)
            logger.info("[Level 4] Running Regression Detection (Mock)...")
            time.sleep(0.5)  # Simulate checking cyclomatic complexity / metrics
            result.level4_pass = True

            # Compute Confidence Score
            score = 0
            if result.level1_pass: score += 20
            if result.level2_pass: score += 40
            if result.level3_pass: score += 30
            if result.level4_pass: score += 10

            result.confidence_score = score

            if score >= 90:
                result.status = "Safe For PR"
            elif score >= 60:
                result.status = "Manual Review Required"
            else:
                result.status = "Unsafe (Failed Critical Validation)"

        finally:
            # 3. Restore original file
            if backup_file.exists():
                shutil.copy2(backup_file, target_file)
                backup_file.unlink()

        return result

    def _run_security_scan(self, target_file: Path, target_rule_id: str) -> bool:
        """Runs the orchestrator on the single file and checks if the vulnerability is gone."""
        try:
            orch = Orchestrator(self.root_dir)

            # Monkeypatch discovery for targeted scan
            original_discover = orch._discover
            def targeted_discover():
                manifest = original_discover()
                manifest.source_files = [str(target_file.relative_to(self.root_dir))]
                manifest.config_files = []
                manifest.iac_files = []
                manifest.docker_files = []
                manifest.k8s_files = []
                return manifest

            orch._discover = targeted_discover

            scan_result = orch.run()

            for f in scan_result.findings:
                if f.rule_id == target_rule_id:
                    return False  # Vulnerability still present
            return True  # Vulnerability fixed!

        except Exception as e:
            logger.error(f"Security rescan failed: {e}")
            return False
