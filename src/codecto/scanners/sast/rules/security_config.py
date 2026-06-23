"""
Security configuration rules — B101, B103, B104, B108, B110/B112, B201.

Performance: each rule gates on ImportContext before doing any AST walk.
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


def _finding(rule_id: str, title: str, description: str, severity: Severity,
             node: ast.AST, file_path: str, scanner_name: str,
             cwe_id: str, owasp_id: str, fix: str,
             confidence: ConfidenceLevel = ConfidenceLevel.HIGH) -> Finding:
    return Finding(
        id=rule_id, title=title, description=description,
        severity=severity, category=FindingCategory.SECURITY,
        confidence=confidence, location=_loc(node, file_path),
        rule_id=rule_id, scanner=scanner_name,
        cwe_id=cwe_id, owasp_id=owasp_id, fix_suggestion=fix,
    )


# ---------------------------------------------------------------------------
# B101 — assert used for security enforcement  (CWE-617)
# ---------------------------------------------------------------------------
# assert statements are stripped by Python when run with -O (optimised mode),
# so they must never be used to enforce security-sensitive checks.

def check_assert_security(root: AstNode, file_path: str, scanner: str,
                           ctx: ImportContext) -> list[Finding]:
    """Flag assert statements whose test references security-relevant names."""
    if not root.raw_node:
        return []

    _SECURITY_KEYWORDS = {
        "auth", "authenticated", "is_admin", "permission", "authorized",
        "login", "logged", "role", "access", "token", "user",
    }

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Assert):
            continue
        # Collect all Name ids in the test expression
        names = {n.id.lower() for n in ast.walk(node.test) if isinstance(n, ast.Name)}
        if names & _SECURITY_KEYWORDS:
            findings.append(_finding(
                "SAST-CFG-B101",
                "Assert used for security check (B101)",
                "assert statements are disabled when Python runs with -O. "
                "Never use assert to enforce authentication or authorisation checks.",
                Severity.MEDIUM, node, file_path, scanner,
                "CWE-617", "A07:2021",
                "Replace with an explicit if/raise pattern: "
                "`if not is_authenticated: raise PermissionError()`",
            ))
    return findings


# ---------------------------------------------------------------------------
# B103 — chmod setting permissive mode  (CWE-732)
# ---------------------------------------------------------------------------

# Octal values that are too permissive
_PERMISSIVE_MODES = {0o777, 0o775, 0o666, 0o664, 0o776, 0o767, 0o677}


def check_chmod_permissive(root: AstNode, file_path: str, scanner: str,
                            ctx: ImportContext) -> list[Finding]:
    """Flag os.chmod calls with world-writable or overly permissive modes."""
    if not ctx.has_os or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "chmod"):
            continue
        if len(node.args) < 2:
            continue
        mode_arg = node.args[1]
        if isinstance(mode_arg, ast.Constant) and isinstance(mode_arg.value, int):
            if mode_arg.value in _PERMISSIVE_MODES:
                findings.append(_finding(
                    "SAST-CFG-B103",
                    f"Permissive file mode in chmod ({oct(mode_arg.value)}) (B103)",
                    f"os.chmod() called with mode {oct(mode_arg.value)} which grants "
                    "excessive permissions. World-writable files can be modified by any user.",
                    Severity.MEDIUM, node, file_path, scanner,
                    "CWE-732", "A01:2021",
                    "Use restrictive permissions: os.chmod(path, 0o644) for files, "
                    "0o755 for directories.",
                ))
    return findings


# ---------------------------------------------------------------------------
# B104 — Binding to all network interfaces  (CWE-605)
# ---------------------------------------------------------------------------

_ALL_INTERFACES = {"0.0.0.0", "::"}


def check_bind_all_interfaces(root: AstNode, file_path: str, scanner: str,
                               ctx: ImportContext) -> list[Finding]:
    """Flag socket.bind() or server.bind() calls using 0.0.0.0."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr in {"bind", "run"}):
            continue
        # Check first argument or host keyword argument
        host_val = None
        if node.args:
            host_val = node.args[0]
        for kw in node.keywords:
            if kw.arg in {"host", "address"}:
                host_val = kw.value
        if host_val and isinstance(host_val, ast.Constant):
            if host_val.value in _ALL_INTERFACES:
                findings.append(_finding(
                    "SAST-CFG-B104",
                    f"Binding to all interfaces ({host_val.value!r}) (B104)",
                    f"Service bound to `{host_val.value}` listens on ALL network interfaces. "
                    "In production this exposes the service beyond intended boundaries.",
                    Severity.MEDIUM, node, file_path, scanner,
                    "CWE-605", "A05:2021",
                    "Bind to a specific interface (e.g. '127.0.0.1') unless broad "
                    "exposure is intentional and protected by a firewall.",
                    ConfidenceLevel.MEDIUM,
                ))
    return findings


# ---------------------------------------------------------------------------
# B108 — Insecure temp file creation (mktemp)  (CWE-377)
# ---------------------------------------------------------------------------

_UNSAFE_TMPFILE_FUNCS = {"mktemp"}


def check_insecure_tempfile(root: AstNode, file_path: str, scanner: str,
                             ctx: ImportContext) -> list[Finding]:
    """Flag tempfile.mktemp() — creates a temp filename without creating the file."""
    if not ctx.imports_any("tempfile") or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = None
        if isinstance(func, ast.Attribute):
            name = func.attr
        elif isinstance(func, ast.Name):
            name = func.id
        if name in _UNSAFE_TMPFILE_FUNCS:
            findings.append(_finding(
                "SAST-CFG-B108",
                "Insecure temp file creation — mktemp() (B108)",
                "`tempfile.mktemp()` returns a filename without creating the file. "
                "A race condition (TOCTOU) exists between name generation and file creation.",
                Severity.MEDIUM, node, file_path, scanner,
                "CWE-377", "A01:2021",
                "Use `tempfile.NamedTemporaryFile()` or `tempfile.mkstemp()` which "
                "atomically create the file, eliminating the race condition.",
            ))
    return findings


# ---------------------------------------------------------------------------
# B110 — try/except: pass (bare swallow)  (CWE-390)
# B112 — try/except: continue             (CWE-390)
# ---------------------------------------------------------------------------

def check_bare_except_swallow(root: AstNode, file_path: str, scanner: str,
                               ctx: ImportContext) -> list[Finding]:
    """Flag try/except blocks that silently swallow all exceptions."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Try):
            continue
        for handler in node.handlers:
            # Bare `except:` or `except Exception:` with no type filter
            if handler.type is None or (
                isinstance(handler.type, ast.Name) and handler.type.id == "Exception"
            ):
                # Body is just `pass` or just `continue`
                body = handler.body
                if len(body) == 1:
                    if isinstance(body[0], ast.Pass):
                        findings.append(_finding(
                            "SAST-CFG-B110",
                            "Bare exception swallowed with pass (B110)",
                            "A bare `except: pass` silently discards all exceptions including "
                            "KeyboardInterrupt and SystemExit. Security-relevant failures become invisible.",
                            Severity.LOW, handler, file_path, scanner,
                            "CWE-390", "A09:2021",
                            "Log the exception or raise a more specific one. "
                            "Never use `except: pass` in production code.",
                            ConfidenceLevel.HIGH,
                        ))
                    elif isinstance(body[0], (ast.Continue,)):
                        findings.append(_finding(
                            "SAST-CFG-B112",
                            "Bare exception swallowed with continue (B112)",
                            "A bare `except: continue` silently discards all exceptions in a loop. "
                            "Security failures are hidden.",
                            Severity.LOW, handler, file_path, scanner,
                            "CWE-390", "A09:2021",
                            "Log the exception before continuing: `except Exception as e: logger.warning(e)`",
                            ConfidenceLevel.HIGH,
                        ))
    return findings


# ---------------------------------------------------------------------------
# B201 — Flask debug=True  (CWE-94)
# ---------------------------------------------------------------------------

def check_flask_debug(root: AstNode, file_path: str, scanner: str,
                      ctx: ImportContext) -> list[Finding]:
    """Flag Flask app.run(debug=True) — exposes an interactive debugger."""
    if not ctx.has_flask or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "run"):
            continue
        for kw in node.keywords:
            if kw.arg == "debug" and isinstance(kw.value, ast.Constant):
                if kw.value.value is True:
                    findings.append(_finding(
                        "SAST-CFG-B201",
                        "Flask debug=True in app.run() (B201)",
                        "`app.run(debug=True)` enables Werkzeug's interactive debugger. "
                        "In production this allows arbitrary code execution by any user "
                        "who can trigger an exception.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-94", "A05:2021",
                        "Set debug mode via environment variable: "
                        "`app.run(debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true')`",
                    ))
    return findings


# ---------------------------------------------------------------------------
# B320 — lxml etree.fromstring without resolve_entities=False  (CWE-611)
# ---------------------------------------------------------------------------

def check_lxml_xxe(root: AstNode, file_path: str, scanner: str,
                   ctx: ImportContext) -> list[Finding]:
    """Flag lxml.etree parsers that allow external entity resolution."""
    if not ctx.has_lxml or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute):
            full = f"{func.value.id}.{func.attr}" if isinstance(func.value, ast.Name) else func.attr
        else:
            full = getattr(func, "id", "")

        if full not in {"etree.XMLParser", "etree.fromstring", "etree.parse",
                        "XMLParser", "fromstring", "parse"}:
            continue

        # Check if resolve_entities=False is present (safe usage)
        safe = any(
            kw.arg == "resolve_entities" and isinstance(kw.value, ast.Constant)
            and kw.value.value is False
            for kw in node.keywords
        )
        if not safe and node.args:
            findings.append(_finding(
                "SAST-CFG-B320",
                "lxml parser without resolve_entities=False (B320)",
                f"`{full}` called without `resolve_entities=False`. "
                "lxml resolves external entities by default, enabling XXE attacks.",
                Severity.HIGH, node, file_path, scanner,
                "CWE-611", "A05:2021",
                "Use: `parser = etree.XMLParser(resolve_entities=False); "
                "etree.fromstring(data, parser)`",
                ConfidenceLevel.MEDIUM,
            ))
    return findings


# ---------------------------------------------------------------------------
# Django security misconfigurations  (CWE-16)
# ---------------------------------------------------------------------------

_DJANGO_UNSAFE_SETTINGS: dict[str, tuple[object, str, str]] = {
    "DEBUG": (True, "SAST-CFG-DJ001",
              "Django DEBUG=True in settings — exposes tracebacks and configuration "
              "to all users. Never enable in production."),
    "ALLOWED_HOSTS": ([], "SAST-CFG-DJ002",
                      "Django ALLOWED_HOSTS=[] allows any host header. "
                      "Set it to your actual domain names."),
    "SECRET_KEY": (None, "SAST-CFG-DJ003",
                   "Django SECRET_KEY appears hardcoded. "
                   "Load from environment: SECRET_KEY = os.environ['DJANGO_SECRET_KEY']"),
}


def check_django_settings(root: AstNode, file_path: str, scanner: str,
                           ctx: ImportContext) -> list[Finding]:
    """Flag dangerous Django settings.py values."""
    if not ctx.has_django or not root.raw_node:
        return []

    # Only run on files that look like Django settings
    # (module-level assignments of known settings variables)
    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            name = target.id
            if name == "DEBUG" and isinstance(node.value, ast.Constant):
                if node.value.value is True:
                    findings.append(_finding(
                        "SAST-CFG-DJ001",
                        "Django DEBUG=True (settings misconfiguration)",
                        "DEBUG=True in Django settings exposes full tracebacks and "
                        "configuration details to all users in production.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-16", "A05:2021",
                        "Set DEBUG = False in production. Use environment variable: "
                        "`DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'`",
                    ))
            elif name == "SECRET_KEY" and isinstance(node.value, ast.Constant):
                val = node.value.value
                if isinstance(val, str) and len(val) > 5 and val not in {"", "changeme"}:
                    findings.append(_finding(
                        "SAST-CFG-DJ003",
                        "Django SECRET_KEY hardcoded in settings",
                        "The Django SECRET_KEY is hardcoded in source code. "
                        "Anyone with repository access can forge signed cookies and sessions.",
                        Severity.CRITICAL, node, file_path, scanner,
                        "CWE-798", "A07:2021",
                        "Load from environment: `SECRET_KEY = os.environ['DJANGO_SECRET_KEY']`",
                    ))
            elif name == "ALLOWED_HOSTS" and isinstance(node.value, ast.List):
                # Check for wildcard "*"
                has_wildcard = any(
                    isinstance(elt, ast.Constant) and elt.value == "*"
                    for elt in node.value.elts
                )
                if has_wildcard:
                    findings.append(_finding(
                        "SAST-CFG-DJ002",
                        "Django ALLOWED_HOSTS contains wildcard '*'",
                        "ALLOWED_HOSTS=['*'] allows any host header, enabling "
                        "HTTP host header injection attacks.",
                        Severity.MEDIUM, node, file_path, scanner,
                        "CWE-16", "A05:2021",
                        "Set ALLOWED_HOSTS to your actual domain names: "
                        "`ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']`",
                    ))
    return findings
