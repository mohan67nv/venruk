"""
Configuration auditor — scans .env, YAML, TOML for insecure settings (Phase 2C.3).
"""

from __future__ import annotations

import re
from pathlib import Path

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from venruk.plugins.base import BaseScannerPlugin
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

_INSECURE_PATTERNS: list[tuple[str, str, Severity, str]] = [
    (r"DEBUG\s*=\s*true", "Debug mode enabled in production config", Severity.HIGH, "CONFIG-DEBUG"),
    (r"SECRET_KEY\s*=\s*['\"]?(changeme|secret|password)['\"]?", "Weak default SECRET_KEY", Severity.CRITICAL, "CONFIG-WEAK-SECRET"),
    (r"password\s*=\s*['\"]?[^'\"\\s]+['\"]?", "Hardcoded password in config file", Severity.CRITICAL, "CONFIG-HARDCODED-PASS"),
    (r"AWS_SECRET_ACCESS_KEY\s*=", "AWS secret in plaintext config", Severity.CRITICAL, "CONFIG-AWS-SECRET"),
    (r"ssl_verify\s*=\s*false", "SSL verification disabled", Severity.HIGH, "CONFIG-SSL-OFF"),
    (r"allow_all_origins\s*=\s*true", "CORS allow all origins", Severity.MEDIUM, "CONFIG-CORS"),
]

_CONFIG_GLOBS = ("*.env", ".env", "*.yaml", "*.yml", "*.toml", "*.json")


class ConfigAuditScanner(BaseScannerPlugin):
    """Scans configuration files for insecure defaults and misconfigurations."""

    _name = "config_audit"
    _version = "0.2.0"
    _description = "Detects insecure configurations in .env, YAML, TOML, and JSON files"
    _categories = ["configuration", "security"]
    _supported_languages = ["*"]

    def scan(self, context: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        root = Path(context.manifest.root_path)

        candidates: set[Path] = set()
        for rel in context.manifest.config_files:
            candidates.add(root / rel)
        for pattern in _CONFIG_GLOBS:
            for cfg_path in root.glob(f"**/{pattern}"):
                if cfg_path.is_file() and ".venruk" not in cfg_path.parts:
                    candidates.add(cfg_path)

        for cfg_path in sorted(candidates):
            try:
                text = cfg_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(cfg_path.relative_to(root))
            for regex, desc, severity, rule_id in _INSECURE_PATTERNS:
                if re.search(regex, text, re.IGNORECASE):
                    findings.append(
                        Finding(
                            id=f"CONFIG-{hash(rel + rule_id) % 10**8}",
                            title=desc,
                            description=f"Insecure setting detected in {rel}",
                            severity=severity,
                            category=FindingCategory.CONFIGURATION,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=rel,
                                start_line=1,
                                end_line=1,
                                snippet=desc,
                            ),
                            rule_id=rule_id,
                            scanner="config_audit",
                        )
                    )
        logger.debug("config_audit_scan_complete", findings=len(findings))
        return findings
