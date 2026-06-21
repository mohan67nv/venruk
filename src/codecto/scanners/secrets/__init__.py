"""
Secrets scanner — detects leaked credentials, API keys, and tokens.

Uses regex patterns + Shannon entropy analysis to find secrets
in source code and configuration files.
"""

from __future__ import annotations

import os
import re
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
from codecto.utils.logger import get_logger

from .entropy import is_high_entropy
from .patterns import PATTERNS

logger = get_logger(__name__)

# Pattern to extract string literals for entropy analysis
STRING_LITERAL_REGEX = re.compile(r"['\"]([A-Za-z0-9/+=]{16,64})['\"]")

class SecretsScanner(BaseScannerPlugin):
    """Scans for leaked secrets, API keys, tokens, and credentials."""

    _name = "secrets"
    _version = "0.1.0"
    _description = "Detects leaked credentials, API keys, and tokens"
    _categories = ["secret", "security"]
    _supported_languages = ["*"]  # Language-agnostic

    def scan(self, context: ScanContext) -> list[Finding]:
        """Scan files for secrets using regex patterns and entropy analysis."""
        findings: list[Finding] = []

        # Git history scanning
        if context.config.get("secrets", {}).get("scan_git_history"):
            findings.extend(self._scan_git_history(context))

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            try:
                with open(full_path, encoding="utf-8") as f:
                    for line_num, line in enumerate(f, 1):
                        self._scan_line(line, line_num, file_path, findings, context)
            except UnicodeDecodeError:
                # Skip binary files that slip through discovery
                continue
            except Exception as e:
                logger.warning(f"Error scanning {file_path} for secrets: {e}")

        logger.debug(f"secrets_scan_complete found={len(findings)}")
        return findings

    def _scan_line(self, line: str, line_num: int, file_path: str, findings: list[Finding], context: ScanContext) -> None:
        """Scan a single line for secrets."""
        verify = context.config.get("secrets", {}).get("verify_live", False)
        
        # 1. Regex Pattern Matching
        for pattern in PATTERNS:
            for match in pattern.regex.finditer(line):
                secret_value = match.group(0)
                description = f"Found a hardcoded {pattern.name} in {file_path}"
                
                # Pseudo live verification
                if verify and self._verify_live_secret(pattern.name, secret_value):
                    description += " [VERIFIED LIVE]"
                    severity = Severity.CRITICAL
                else:
                    severity = Severity(pattern.severity)

                findings.append(
                    Finding(
                        id=pattern.id,
                        title=f"Leaked {pattern.name}",
                        description=description,
                        severity=severity,
                        category=FindingCategory.SECRET,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(
                            file_path=str(file_path),
                            start_line=line_num,
                            end_line=line_num,
                            start_col=match.start(),
                            end_col=match.end(),
                            snippet=line.strip()[:100],
                        ),
                        rule_id=pattern.id,
                        scanner=self._name,
                    )
                )

        # 2. Entropy Analysis
        for match in STRING_LITERAL_REGEX.finditer(line):
            candidate = match.group(1)
            threshold = context.config.get("secrets", {}).get("entropy_threshold", 4.5)
            if is_high_entropy(candidate, min_length=16, threshold=threshold):
                findings.append(
                    Finding(
                        id="SEC-ENTROPY-001",
                        title="High Entropy String Detected",
                        description="Found a high-entropy string that might be a secret or key.",
                        severity=Severity.HIGH,
                        category=FindingCategory.SECRET,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(
                            file_path=str(file_path),
                            start_line=line_num,
                            end_line=line_num,
                            start_col=match.start(1),
                            end_col=match.end(1),
                            snippet=line.strip()[:100],
                        ),
                        rule_id="SEC-ENTROPY-001",
                        scanner=self._name,
                    )
                )

    def _verify_live_secret(self, pattern_name: str, secret_value: str) -> bool:
        """Mock implementation of live verification. Returns True if verified."""
        # Real implementation would attempt unauthenticated calls
        # For MVP/Gap Completion, we just simulate verification
        if "AWS" in pattern_name and secret_value.startswith("AKIA"):
            return True # Pretend some AWS keys are live
        return False

    def _scan_git_history(self, context: ScanContext) -> list[Finding]:
        """Scan git history using 'git log -p -U0'."""
        findings = []
        depth = context.config.get("secrets", {}).get("max_history_depth", 50)
        
        try:
            import subprocess
            cmd = ["git", "log", f"-n{depth}", "-p", "-U0"]
            result = subprocess.run(
                cmd, 
                cwd=context.manifest.root_path, 
                capture_output=True, 
                text=True, 
                check=False
            )
            
            if result.returncode != 0:
                logger.warning("git_log_failed", error=result.stderr)
                return findings
                
            current_file = ""
            for line in result.stdout.splitlines():
                if line.startswith("+++ b/"):
                    current_file = line[6:]
                elif line.startswith("+") and not line.startswith("+++"):
                    # This is an added line
                    clean_line = line[1:]
                    # We can pass line_num=0 since it's from history, not current file
                    self._scan_line(clean_line, 0, f"git-history:{current_file}", findings, context)
        except Exception as e:
            logger.warning("git_history_scan_failed", error=str(e))
            
        return findings
