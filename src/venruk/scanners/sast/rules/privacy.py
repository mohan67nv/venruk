"""
Privacy scan rules — CC-PRV-001…002 (NE-1 starter; expanded in NE-5).

Detects personally identifiable information logged or emitted without redaction.
"""

from __future__ import annotations

import ast
import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext

_EMAIL_LITERAL = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
)
_SSN_LITERAL = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_LITERAL = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")

_PII_VAR_NAMES = {
    "email", "user_email", "mail", "ssn", "social_security", "phone", "mobile",
    "telephone", "passport", "national_id",
}

_LOG_METHODS = {"debug", "info", "warning", "error", "critical", "exception", "log"}


def _loc(node: ast.AST, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        start_col=getattr(node, "col_offset", 0),
        end_col=getattr(node, "end_col_offset", 0),
    )


def _finding(
    rule_id: str,
    title: str,
    desc: str,
    node: ast.AST,
    fp: str,
    sc: str,
    fix: str,
    conf: ConfidenceLevel = ConfidenceLevel.HIGH,
) -> Finding:
    return Finding(
        id=rule_id,
        title=title,
        description=desc,
        severity=Severity.MEDIUM,
        category=FindingCategory.SECURITY,
        confidence=conf,
        location=_loc(node, fp),
        rule_id=rule_id,
        scanner=sc,
        cwe_id="CWE-532",
        owasp_id="A09:2021",
        fix_suggestion=fix,
    )


def _attr_name(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _string_fragments(node: ast.expr) -> list[str]:
    parts: list[str] = []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        parts.append(node.value)
    elif isinstance(node, ast.JoinedStr):
        for val in node.values:
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                parts.append(val.value)
    return parts


def _names_in(node: ast.expr) -> set[str]:
    return {n.id.lower() for n in ast.walk(node) if isinstance(n, ast.Name)}


def check_pii_in_logs(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """CC-PRV-001…002 — PII in log statements."""
    if not ctx.imports_any("logging", "loguru", "structlog") or not root.raw_node:
        return []

    findings: list[Finding] = []
    seen: set[int] = set()

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        method = _attr_name(node.func).split(".")[-1].lower()
        if method not in _LOG_METHODS or not node.args:
            continue

        msg = node.args[0]
        line = getattr(node, "lineno", 0)
        if line in seen:
            continue

        text_blob = " ".join(_string_fragments(msg))
        names = _names_in(msg)

        # CC-PRV-001 — email in logs
        if _EMAIL_LITERAL.search(text_blob) or names & {"email", "user_email", "mail"}:
            seen.add(line)
            findings.append(
                _finding(
                    "CC-PRV-001",
                    "Privacy — email address in log statement",
                    "Log message appears to include an email address or email variable. "
                    "PII in logs violates GDPR/CCPA retention and access controls.",
                    node,
                    file_path,
                    scanner,
                    "Redact emails in logs (hash or truncate). Use structured logging with "
                    "`extra={'user_id': opaque_id}` instead of raw email.",
                )
            )
            continue

        # CC-PRV-002 — SSN / phone in logs
        if (
            _SSN_LITERAL.search(text_blob)
            or _PHONE_LITERAL.search(text_blob)
            or names & {"ssn", "social_security", "phone", "mobile", "telephone"}
        ):
            seen.add(line)
            findings.append(
                _finding(
                    "CC-PRV-002",
                    "Privacy — sensitive identifier in log statement",
                    "Log message appears to include SSN/phone patterns or named PII variables.",
                    node,
                    file_path,
                    scanner,
                    "Never log government IDs or phone numbers. Mask all but last 4 digits if required.",
                )
            )

    return findings
