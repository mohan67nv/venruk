"""Java SAST rules — beta (MRP-03 / ES3). Regex line scan until tree-sitter Java ships."""

from __future__ import annotations

import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity

_JAVA_SQL_CONCAT = re.compile(
    r'execute(?:Query|Update)?\s*\(\s*"[^"]*"\s*\+',
    re.IGNORECASE,
)
_JAVA_HARDCODED = re.compile(
    r'(password|secret|api[_-]?key)\s*=\s*"[^"]{8,}"',
    re.IGNORECASE,
)


def check_java_source(source: str, file_path: str, scanner_name: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if _JAVA_SQL_CONCAT.search(line):
            findings.append(
                Finding(
                    id="CC-JVA-001",
                    title="SQL Injection (Java) — string concatenation in execute",
                    description="Dynamic SQL built via concatenation in JDBC execute call.",
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(file_path=file_path, start_line=lineno, end_line=lineno),
                    rule_id="CC-JVA-001",
                    scanner=scanner_name,
                    cwe_id="CWE-89",
                )
            )
        if _JAVA_HARDCODED.search(line):
            findings.append(
                Finding(
                    id="CC-JVA-002",
                    title="Hardcoded Credential (Java)",
                    description="Hardcoded credential assignment detected.",
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(file_path=file_path, start_line=lineno, end_line=lineno),
                    rule_id="CC-JVA-002",
                    scanner=scanner_name,
                    cwe_id="CWE-798",
                )
            )
    return findings
