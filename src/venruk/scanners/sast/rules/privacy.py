"""
Privacy scan rules — CC-PRV-001…010.

Detects PII in logs, analytics payloads, and unredacted exports.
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
_CC_LITERAL = re.compile(r"\b(?:\d[ -]*?){13,16}\b")

_PII_VAR_NAMES = {
    "email", "user_email", "mail", "ssn", "social_security", "phone", "mobile",
    "telephone", "passport", "national_id",
}

_LOG_METHODS = {"debug", "info", "warning", "error", "critical", "exception", "log"}

_ANALYTICS_METHODS = {"track", "identify", "capture", "page", "alias"}

_SENSITIVE_EXPORT_KEYS = {
    "ssn", "social_security", "password", "password_hash", "credit_card", "pan",
    "account_number", "passport", "national_id",
}

_REQUEST_ROOTS = {"request", "req"}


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


def _is_request_driven(node: ast.expr) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            if n.value.id in _REQUEST_ROOTS:
                return True
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            if n.value.id in _REQUEST_ROOTS:
                return True
    return False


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


def _check_extended_log_pii(root: ast.AST, file_path: str, scanner: str, ctx: ImportContext) -> list[Finding]:
    if not ctx.imports_any("logging", "loguru", "structlog") or not root:
        return []
    findings: list[Finding] = []
    seen: set[int] = set()
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        method = _attr_name(node.func).split(".")[-1].lower()
        if method not in _LOG_METHODS or not node.args:
            continue
        line = getattr(node, "lineno", 0)
        if line in seen:
            continue
        msg = node.args[0]
        text_blob = " ".join(_string_fragments(msg))
        names = _names_in(msg)
        for arg in node.args:
            names |= _names_in(arg)
        if names & {"passport", "national_id", "passport_number"} or any(
            "passport" in n or "national_id" in n for n in names
        ):
            seen.add(line)
            findings.append(
                _finding(
                    "CC-PRV-003",
                    "Privacy — passport or national ID in log",
                    "Government identifier variable logged without redaction.",
                    node,
                    file_path,
                    scanner,
                    "Remove passport/national ID from log messages.",
                )
            )
            continue
        if _CC_LITERAL.search(text_blob) or names & {"credit_card", "card_number", "pan"}:
            seen.add(line)
            findings.append(
                _finding(
                    "CC-PRV-004",
                    "Privacy — payment card data in log",
                    "Credit card number or PAN appears in log output.",
                    node,
                    file_path,
                    scanner,
                    "Never log full card numbers; store only last 4 digits if needed.",
                )
            )
            continue
        if _is_request_driven(msg) or names & {"user", "profile", "request"}:
            if isinstance(msg, (ast.JoinedStr, ast.BinOp)) or _is_request_driven(msg):
                seen.add(line)
                findings.append(
                    _finding(
                        "CC-PRV-005",
                        "Privacy — request/user payload in log",
                        "Log includes raw request or user object content.",
                        node,
                        file_path,
                        scanner,
                        "Log opaque identifiers only, not full request bodies.",
                    )
                )
    return findings


def _check_print_pii(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        if not (isinstance(node.func, ast.Name) and node.func.id == "print"):
            continue
        if not node.args:
            continue
        for arg in node.args:
            names = _names_in(arg)
            text = " ".join(_string_fragments(arg))
            if names & _PII_VAR_NAMES or _EMAIL_LITERAL.search(text):
                findings.append(
                    _finding(
                        "CC-PRV-006",
                        "Privacy — PII emitted via print()",
                        "`print()` exposes PII to stdout without structured redaction.",
                        node,
                        file_path,
                        scanner,
                        "Use structured logging with redaction instead of print().",
                    )
                )
                break
    return findings


def _check_analytics_pii(root: ast.AST, file_path: str, scanner: str, ctx: ImportContext) -> list[Finding]:
    if not ctx.imports_any("analytics", "segment", "mixpanel", "amplitude"):
        return []
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        method = _attr_name(node.func).split(".")[-1]
        if method not in _ANALYTICS_METHODS:
            continue
        for arg in node.args[1:] + [kw.value for kw in node.keywords if kw.value]:
            if _EMAIL_LITERAL.search(" ".join(_string_fragments(arg))) or _names_in(arg) & _PII_VAR_NAMES:
                findings.append(
                    _finding(
                        "CC-PRV-007",
                        "Privacy — raw PII sent to analytics",
                        "Analytics track/identify call includes email or PII fields.",
                        node,
                        file_path,
                        scanner,
                        "Hash or pseudonymize identifiers before analytics export.",
                    )
                )
                break
        for kw in node.keywords:
            if kw.arg in {"email", "phone", "ssn", "user_email"} and kw.value:
                findings.append(
                    _finding(
                        "CC-PRV-008",
                        "Privacy — named PII field in analytics payload",
                        f"Analytics keyword `{kw.arg}` sends direct PII to third party.",
                        node,
                        file_path,
                        scanner,
                        "Use hashed user_id instead of raw PII in analytics properties.",
                    )
                )
                break
    return findings


def _check_export_redaction(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    export_funcs: set[str] = set()
    for node in ast.walk(root):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(k in node.name.lower() for k in ("export", "download", "dump", "report")):
                export_funcs.add(node.name)
    for node in ast.walk(root):
        if isinstance(node, ast.Return) and node.value and isinstance(node.value, ast.Dict):
            for key in node.value.keys:
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    if key.value.lower() in _SENSITIVE_EXPORT_KEYS:
                        findings.append(
                            _finding(
                                "CC-PRV-009",
                                "Privacy — sensitive field in export response",
                                f"Export returns `{key.value}` without visible redaction.",
                                node,
                                file_path,
                                scanner,
                                "Redact or mask sensitive fields before export.",
                            )
                        )
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {"writerow", "write"}:
                for arg in node.args:
                    if isinstance(arg, (ast.List, ast.Tuple)):
                        for elt in arg.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                if elt.value.lower() in _SENSITIVE_EXPORT_KEYS:
                                    findings.append(
                                        _finding(
                                            "CC-PRV-010",
                                            "Privacy — sensitive column in CSV/data export",
                                            f"Export writes `{elt.value}` column without masking.",
                                            node,
                                            file_path,
                                            scanner,
                                            "Drop or hash sensitive columns in bulk exports.",
                                        )
                                    )
    return findings


def check_privacy(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """Run CC-PRV-001…010 privacy checks."""
    if not root.raw_node:
        return []
    raw = root.raw_node
    findings: list[Finding] = []
    findings.extend(check_pii_in_logs(root, file_path, scanner, ctx))
    findings.extend(_check_extended_log_pii(raw, file_path, scanner, ctx))
    findings.extend(_check_print_pii(raw, file_path, scanner))
    findings.extend(_check_analytics_pii(raw, file_path, scanner, ctx))
    findings.extend(_check_export_redaction(raw, file_path, scanner))
    return findings


def prv_rule_ids() -> set[str]:
    return {f"CC-PRV-{i:03d}" for i in range(1, 11)}
