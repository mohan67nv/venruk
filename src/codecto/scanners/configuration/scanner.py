import re
from typing import Any

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
    ScanContext,
)
from codecto.plugins.base import BaseScannerPlugin


class ConfigurationScanner(BaseScannerPlugin):
    """
    Scans configuration files (.env, yaml, json, toml) for insecure defaults.
    """

    _name = "configuration"
    _version = "1.0.0"
    _description = "Scans config files for insecure defaults like DEBUG=True"
    _categories = [FindingCategory.CONFIGURATION]

    # Common patterns for insecure config values
    INSECURE_PATTERNS = [
        (r'debug\s*[:=]\s*(true|1|"true"|\'true\')', "Debug mode enabled in configuration.", Severity.HIGH),
        (r'ssl_enabled\s*[:=]\s*(false|0|"false"|\'false\')', "SSL explicitly disabled in configuration.", Severity.CRITICAL),
        (r'verify_ssl\s*[:=]\s*(false|0|"false"|\'false\')', "SSL verification explicitly disabled.", Severity.CRITICAL),
        (r'cors_allowed_origins\s*[:=]\s*(\*|"\*"|\'\*\')', "CORS allowed origins set to wildcard (*).", Severity.HIGH),
    ]

    # Look for obvious credentials in .env
    ENV_SECRET_KEYS = re.compile(r'(?i).*(password|secret|token|key|auth|api_key|access_key).*=')

    def scan(self, context: ScanContext) -> list[Finding]:
        findings = []

        config_files = {
            path: self._read_file(context.manifest.root_path, path)
            for path in context.manifest.source_files
            if path.endswith(('.yml', '.yaml', '.json', '.toml', '.env')) or '.env.' in path
        }

        for file_path, content in config_files.items():
            if not content:
                continue
                
            if file_path.endswith('.env') or '.env.' in file_path:
                findings.extend(self._scan_env(file_path, content))
            
            findings.extend(self._scan_insecure_defaults(file_path, content))

        return findings

    def _read_file(self, root_path: str, rel_path: str) -> str:
        import os
        full_path = os.path.join(root_path, rel_path)
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return ""

    def _scan_env(self, file_path: str, content: str) -> list[Finding]:
        findings = []
        lines = content.splitlines()

        for i, line in enumerate(lines, start=1):
            stripped_line = line.strip()
            # Skip comments and empty lines
            if not stripped_line or stripped_line.startswith('#'):
                continue
            
            if self.ENV_SECRET_KEYS.match(stripped_line):
                # Ignore if value is empty or obviously fake (e.g. YOUR_API_KEY)
                if "=" not in stripped_line:
                    continue
                    
                value = stripped_line.split("=", 1)[-1].strip().strip('"\'')
                if not value or value.upper() in ('YOUR_API_KEY', 'CHANGE_ME', 'TBD', 'TODO', 'REPLACE_ME'):
                    continue

                findings.append(
                    Finding(
                        id="CONF-ENV-001",
                        title="Potential Secret in .env file",
                        description="A sensitive key with a real-looking value was found in a `.env` file. These files should generally not be committed to version control.",
                        severity=Severity.HIGH,
                        category=FindingCategory.CONFIGURATION,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(
                            file_path=file_path,
                            start_line=i,
                            end_line=i,
                            snippet=stripped_line,
                        ),
                        rule_id="CONF-ENV-001",
                        scanner=self.name,
                    )
                )

        return findings

    def _scan_insecure_defaults(self, file_path: str, content: str) -> list[Finding]:
        findings = []
        lines = content.splitlines()

        for i, line in enumerate(lines, start=1):
            line_lower = line.lower()
            
            for pattern, msg, severity in self.INSECURE_PATTERNS:
                if re.search(pattern, line_lower):
                    findings.append(
                        Finding(
                            id=f"CONF-SEC-{severity.value.upper()}",
                            title="Insecure Configuration Default",
                            description=msg,
                            severity=severity,
                            category=FindingCategory.CONFIGURATION,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=file_path,
                                start_line=i,
                                end_line=i,
                                snippet=line.strip(),
                            ),
                            rule_id=f"CONF-SEC-{severity.value.upper()}",
                            scanner=self.name,
                        )
                    )

        return findings

def register() -> ConfigurationScanner:
    return ConfigurationScanner()
