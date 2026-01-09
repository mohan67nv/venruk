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

        for file_path in context.manifest.source_files:
            full_path = os.path.join(context.manifest.root_path, file_path)
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    for line_num, line in enumerate(f, 1):
                        # 1. Regex Pattern Matching
                        for pattern in PATTERNS:
                            for match in pattern.regex.finditer(line):
                                findings.append(
                                    Finding(
                                        id=pattern.id,
                                        title=f"Leaked {pattern.name}",
                                        description=f"Found a hardcoded {pattern.name} in {file_path}",
                                        severity=Severity(pattern.severity),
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
                            if is_high_entropy(candidate, min_length=16, threshold=4.5):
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

            except UnicodeDecodeError:
                # Skip binary files that slip through discovery
                continue
            except Exception as e:
                logger.warning(f"Error scanning {file_path} for secrets: {e}")

        logger.debug(f"secrets_scan_complete found={len(findings)}")
        return findings
