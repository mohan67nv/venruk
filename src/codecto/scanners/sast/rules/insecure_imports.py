"""
Insecure import rules — B401-B413 and additional dangerous stdlib modules.

Strategy: single O(N) walk over import nodes only — no function-body
traversal required. This is the fastest category of SAST rules.

Performance: gate on root.raw_node existence, then iterate import
statements once. Each check is a set membership test.
"""

from __future__ import annotations

import ast

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from codecto.parsers.base import AstNode

from ..rule_context import ImportContext


def _loc(node: ast.AST, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        start_col=getattr(node, "col_offset", 0),
        end_col=getattr(node, "end_col_offset", 0),
    )


# ---------------------------------------------------------------------------
# Dangerous module registry
# Each entry: module_prefix → (rule_id, severity, description, fix_suggestion,
#                               cwe_id, owasp_id)
# ---------------------------------------------------------------------------

_DANGEROUS_MODULES: dict[str, tuple[str, Severity, str, str, str, str]] = {
    # Network protocols — unencrypted/legacy
    "telnetlib": (
        "SAST-IMPORT-B401",
        Severity.HIGH,
        "`telnetlib` implements the Telnet protocol which transmits data including "
        "credentials in plaintext. Use SSH (paramiko) instead.",
        "Replace with SSH: `import paramiko`",
        "CWE-319", "A02:2021",
    ),
    "ftplib": (
        "SAST-IMPORT-B402",
        Severity.MEDIUM,
        "`ftplib` uses FTP which transmits credentials and data in plaintext. "
        "Use SFTP/FTPS or SCP instead.",
        "Use SFTP: `import paramiko` or `import ftputil` with TLS.",
        "CWE-319", "A02:2021",
    ),
    "imaplib": (
        "SAST-IMPORT-B403",
        Severity.MEDIUM,
        "`imaplib` may connect without TLS if not explicitly configured. "
        "Ensure IMAP_SSL is used.",
        "Use: `imaplib.IMAP4_SSL(host)` instead of `imaplib.IMAP4(host)`.",
        "CWE-319", "A02:2021",
    ),
    "poplib": (
        "SAST-IMPORT-B404",
        Severity.MEDIUM,
        "`poplib` may connect without TLS. Use `poplib.POP3_SSL` explicitly.",
        "Use: `poplib.POP3_SSL(host)` instead of `poplib.POP3(host)`.",
        "CWE-319", "A02:2021",
    ),
    "smtplib": (
        "SAST-IMPORT-B405",
        Severity.MEDIUM,
        "`smtplib` requires explicit TLS configuration. Plaintext SMTP transmits "
        "email content and credentials without encryption.",
        "Use `smtp.starttls()` after connecting or use `smtplib.SMTP_SSL`.",
        "CWE-319", "A02:2021",
    ),
    # Insecure XML parsers — XXE vulnerable by default
    "xml.etree.cElementTree": (
        "SAST-IMPORT-B406",
        Severity.HIGH,
        "`xml.etree.cElementTree` is vulnerable to XXE (XML External Entity) attacks. "
        "Use `defusedxml` as a drop-in replacement.",
        "Replace with: `import defusedxml.ElementTree as ET`",
        "CWE-611", "A05:2021",
    ),
    "xml.dom.expatbuilder": (
        "SAST-IMPORT-B407",
        Severity.HIGH,
        "`xml.dom.expatbuilder` is vulnerable to XXE and Billion Laughs attacks.",
        "Replace with: `import defusedxml.minidom`",
        "CWE-611", "A05:2021",
    ),
    "xml.sax": (
        "SAST-IMPORT-B408",
        Severity.HIGH,
        "`xml.sax` parser is vulnerable to XXE attacks by default.",
        "Replace with: `import defusedxml.sax`",
        "CWE-611", "A05:2021",
    ),
    "xml.dom.pulldom": (
        "SAST-IMPORT-B409",
        Severity.HIGH,
        "`xml.dom.pulldom` is vulnerable to XXE attacks by default.",
        "Replace with: `import defusedxml.pulldom`",
        "CWE-611", "A05:2021",
    ),
    # Unsafe serialisation
    "shelve": (
        "SAST-IMPORT-B410",
        Severity.HIGH,
        "`shelve` is backed by `pickle` and is vulnerable to arbitrary code execution "
        "when deserialising untrusted data.",
        "Use a safe serialisation format (JSON, msgpack) for untrusted data.",
        "CWE-502", "A08:2021",
    ),
    "marshal": (
        "SAST-IMPORT-B411",
        Severity.HIGH,
        "`marshal` deserialises arbitrary Python objects and must never be used "
        "with untrusted data.",
        "Use JSON or another schema-validated format for untrusted data.",
        "CWE-502", "A08:2021",
    ),
    # Cryptographic vulnerabilities
    "md5": (
        "SAST-IMPORT-B412",
        Severity.MEDIUM,
        "Direct import of `md5` module uses a cryptographically broken hash algorithm.",
        "Use `hashlib.sha256` instead.",
        "CWE-327", "A02:2021",
    ),
    "sha": (
        "SAST-IMPORT-B413",
        Severity.MEDIUM,
        "Direct import of `sha` module uses SHA-1, a collision-vulnerable algorithm.",
        "Use `hashlib.sha256` or `hashlib.sha3_256` instead.",
        "CWE-327", "A02:2021",
    ),
    # Additional dangerous modules not in Bandit but high-value
    "cgi": (
        "SAST-IMPORT-EXT001",
        Severity.MEDIUM,
        "`cgi` module is deprecated and prone to security issues. "
        "Python 3.13 removed it.",
        "Use a WSGI framework (Flask, Django, FastAPI) instead of CGI.",
        "CWE-16", "A06:2021",
    ),
    "cgitb": (
        "SAST-IMPORT-EXT002",
        Severity.HIGH,
        "`cgitb` enables HTML tracebacks that expose internal application state. "
        "Never use in production.",
        "Use a proper logging framework and error handler instead.",
        "CWE-209", "A05:2021",
    ),
    "xmlrpc.server": (
        "SAST-IMPORT-EXT003",
        Severity.MEDIUM,
        "`xmlrpc.server` exposes a remote execution interface. Ensure it is "
        "protected by authentication and not exposed to untrusted networks.",
        "Add authentication middleware and bind to 127.0.0.1 only.",
        "CWE-306", "A07:2021",
    ),
    "SimpleHTTPServer": (
        "SAST-IMPORT-EXT004",
        Severity.MEDIUM,
        "`SimpleHTTPServer` serves files without authentication. "
        "Never use in production.",
        "Use a production WSGI server with authentication.",
        "CWE-306", "A07:2021",
    ),
}


def check_insecure_imports(root: AstNode, file_path: str, scanner: str,
                            ctx: ImportContext) -> list[Finding]:
    """
    Detect imports of known-dangerous modules.

    Performance: single pass over import nodes only — O(imports) not O(AST).
    Emits at most one finding per dangerous module per file.
    """
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    reported: set[str] = set()

    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Import):
            for alias in node.names:
                _check_module(alias.name, node, file_path, scanner, reported, findings)

        elif isinstance(node, ast.ImportFrom) and node.module:
            _check_module(node.module, node, file_path, scanner, reported, findings)

    return findings


def _check_module(module: str, node: ast.AST, file_path: str, scanner: str,
                  reported: set[str], findings: list[Finding]) -> None:
    # Check both the full module name and its top-level prefix
    candidates = {module}
    if "." in module:
        candidates.add(module.split(".")[0])

    for candidate in candidates:
        if candidate in _DANGEROUS_MODULES and candidate not in reported:
            reported.add(candidate)
            rule_id, severity, desc, fix, cwe, owasp = _DANGEROUS_MODULES[candidate]
            findings.append(Finding(
                id=rule_id,
                title=f"Insecure module import — `{candidate}` ({rule_id})",
                description=desc,
                severity=severity,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=_loc(node, file_path),
                rule_id=rule_id,
                scanner=scanner,
                cwe_id=cwe,
                owasp_id=owasp,
                fix_suggestion=fix,
            ))
