"""Go SAST rules — beta (MRP-03 / ES3). Regex line scan until tree-sitter Go ships."""

from __future__ import annotations

import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity

_GO_SQL_FMT = re.compile(r'fmt\.Sprintf\s*\(\s*"[^"]*%[^"]*"', re.IGNORECASE)
_GO_EXEC = re.compile(r'exec\.Command\s*\([^)]*\+', re.IGNORECASE)


def check_go_source(source: str, file_path: str, scanner_name: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if _GO_SQL_FMT.search(line):
            findings.append(
                Finding(
                    id="CC-GO-001",
                    title="SQL Injection (Go) — fmt.Sprintf SQL",
                    description="SQL built with fmt.Sprintf — use parameterized queries.",
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(file_path=file_path, start_line=lineno, end_line=lineno),
                    rule_id="CC-GO-001",
                    scanner=scanner_name,
                    cwe_id="CWE-89",
                )
            )
        if _GO_EXEC.search(line):
            findings.append(
                Finding(
                    id="CC-GO-002",
                    title="Command Injection (Go) — exec.Command concat",
                    description="Dynamic argument to exec.Command.",
                    severity=Severity.CRITICAL,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(file_path=file_path, start_line=lineno, end_line=lineno),
                    rule_id="CC-GO-002",
                    scanner=scanner_name,
                    cwe_id="CWE-78",
                )
            )
    return findings
