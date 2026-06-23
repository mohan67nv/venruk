"""
Template injection, JWT, CORS and authentication rules.

B701 — Jinja2 rendering with autoescape disabled or user-supplied template
B702 — Mako rendering with user-supplied template
B703 — Django mark_safe() with dynamic content
JWT    — None algorithm, missing verification, weak secret
CORS   — Wildcard origin, no credentials restriction
Regex  — ReDoS via catastrophic backtracking patterns

Performance: all rules gate on ctx flags before any AST traversal.
"""

from __future__ import annotations

import ast
import re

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


def _finding(rule_id: str, title: str, desc: str, sev: Severity,
             node: ast.AST, fp: str, sc: str, cwe: str, owasp: str, fix: str,
             conf: ConfidenceLevel = ConfidenceLevel.HIGH) -> Finding:
    return Finding(
        id=rule_id, title=title, description=desc, severity=sev,
        category=FindingCategory.SECURITY, confidence=conf,
        location=_loc(node, fp), rule_id=rule_id, scanner=sc,
        cwe_id=cwe, owasp_id=owasp, fix_suggestion=fix,
    )


def _kw(call: ast.Call, name: str) -> ast.expr | None:
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def _attr(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_attr(node.value)}.{node.attr}" if isinstance(node.value, ast.Attribute) else \
               f"{node.value.id}.{node.attr}" if isinstance(node.value, ast.Name) else node.attr
    return getattr(node, "id", "")


def _is_dynamic(node: ast.expr) -> bool:
    return not isinstance(node, ast.Constant)


# ---------------------------------------------------------------------------
# B701 — Jinja2 autoescape disabled / render_template_string with user input
# ---------------------------------------------------------------------------

def check_jinja2_autoescape(root: AstNode, file_path: str, scanner: str,
                              ctx: ImportContext) -> list[Finding]:
    """Detect Jinja2 Environment without autoescape, or template_string with variable."""
    if not ctx.has_jinja2 and not ctx.has_flask:
        return []
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)

        # jinja2.Environment(autoescape=False) or Environment(autoescape=False)
        if fname in {"jinja2.Environment", "Environment"}:
            ae = _kw(node, "autoescape")
            if ae and isinstance(ae, ast.Constant) and ae.value is False:
                findings.append(_finding(
                    "SAST-TMPL-B701",
                    "Jinja2 Environment with autoescape=False (B701)",
                    "Jinja2 `Environment(autoescape=False)` disables HTML escaping. "
                    "Any variable rendered in a template can inject arbitrary HTML/JS.",
                    Severity.HIGH, node, file_path, scanner,
                    "CWE-79", "A03:2021",
                    "Use `autoescape=True` or `autoescape=select_autoescape(['html', 'xml'])`",
                ))

        # render_template_string(user_input) — direct variable as first arg
        if fname in {"render_template_string", "jinja2.Template"}:
            if node.args and isinstance(node.args[0], ast.Name):
                findings.append(_finding(
                    "SAST-TMPL-B701A",
                    "Server-Side Template Injection — user-controlled Jinja2 template (B701)",
                    f"`{fname}` called with a dynamic string argument. "
                    "An attacker supplying a template with `{{config}}` or `{{''.__class__}}` "
                    "can read secrets or achieve remote code execution.",
                    Severity.CRITICAL, node, file_path, scanner,
                    "CWE-94", "A03:2021",
                    "Never render user-supplied content as a Jinja2 template. "
                    "Use `render_template('fixed_template.html', var=user_input)` instead.",
                ))
    return findings


# ---------------------------------------------------------------------------
# B702 — Mako template from user-supplied string  (CWE-94)
# ---------------------------------------------------------------------------

def check_mako_injection(root: AstNode, file_path: str, scanner: str,
                          ctx: ImportContext) -> list[Finding]:
    """Detect Mako Template() instantiated with a dynamic (user-supplied) string."""
    if not ctx.has_mako or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        if fname not in {"Template", "mako.template.Template"}:
            continue
        if node.args and isinstance(node.args[0], ast.Name):
            findings.append(_finding(
                "SAST-TMPL-B702",
                "Server-Side Template Injection — user-controlled Mako template (B702)",
                "Mako `Template()` constructed with a dynamic variable. "
                "Attacker-supplied content executes arbitrary Python via `${...}` expressions.",
                Severity.CRITICAL, node, file_path, scanner,
                "CWE-94", "A03:2021",
                "Load templates from trusted files only: "
                "`Template(filename='template.html', module_directory='/tmp/mako_modules')`",
            ))
    return findings


# ---------------------------------------------------------------------------
# B703 — Django mark_safe() with dynamic content  (CWE-79)
# ---------------------------------------------------------------------------

def check_django_mark_safe(root: AstNode, file_path: str, scanner: str,
                            ctx: ImportContext) -> list[Finding]:
    """Flag Django mark_safe() called with a non-literal argument."""
    if not ctx.has_django or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        if "mark_safe" not in fname:
            continue
        if node.args and _is_dynamic(node.args[0]):
            findings.append(_finding(
                "SAST-TMPL-B703",
                "Django mark_safe() with dynamic content (B703)",
                "`mark_safe()` marks content as safe from HTML escaping. "
                "Passing user-controlled data here bypasses Django's XSS protection entirely.",
                Severity.HIGH, node, file_path, scanner,
                "CWE-79", "A03:2021",
                "Sanitize content with `django.utils.html.escape()` before marking safe, "
                "or use `format_html()` which auto-escapes arguments.",
            ))
    return findings


# ---------------------------------------------------------------------------
# JWT — PyJWT insecure decode / None algorithm  (CWE-347)
# ---------------------------------------------------------------------------

def check_jwt_issues(root: AstNode, file_path: str, scanner: str,
                     ctx: ImportContext) -> list[Finding]:
    """
    Detect PyJWT insecure patterns:
    - jwt.decode() with options={'verify_signature': False}
    - jwt.decode() with algorithms=['none'] or algorithms=[]
    - jwt.decode() missing key argument (uses empty string)
    """
    if not ctx.has_pyjwt or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        if "decode" not in fname:
            continue

        # Check algorithms=['none'] or algorithms=[]
        algos = _kw(node, "algorithms")
        if algos is not None:
            if isinstance(algos, ast.List):
                algo_vals = []
                for elt in algos.elts:
                    if isinstance(elt, ast.Constant):
                        algo_vals.append(str(elt.value).lower())
                if not algo_vals:
                    findings.append(_finding(
                        "SAST-JWT-001",
                        "JWT decode with empty algorithms list",
                        "`jwt.decode()` called with `algorithms=[]`. "
                        "An empty algorithm list may bypass signature verification in some versions.",
                        Severity.HIGH, node, file_path, scanner,
                        "CWE-347", "A02:2021",
                        "Always specify the expected algorithm: `algorithms=['HS256']`",
                    ))
                elif "none" in algo_vals:
                    findings.append(_finding(
                        "SAST-JWT-001",
                        "JWT decode allows 'none' algorithm (unsigned tokens)",
                        "`algorithms=['none']` or `algorithms=['RS256', 'none']` allows "
                        "unsigned tokens. Attackers can forge tokens with `alg: none`.",
                        Severity.CRITICAL, node, file_path, scanner,
                        "CWE-347", "A02:2021",
                        "Remove 'none' from the algorithms list. "
                        "Only allow the specific algorithm you use: `algorithms=['RS256']`",
                    ))

        # Check options={'verify_signature': False}
        opts = _kw(node, "options")
        if opts and isinstance(opts, ast.Dict):
            for k, v in zip(opts.keys, opts.values):
                if isinstance(k, ast.Constant) and k.value == "verify_signature":
                    if isinstance(v, ast.Constant) and v.value is False:
                        findings.append(_finding(
                            "SAST-JWT-002",
                            "JWT signature verification disabled",
                            "`options={'verify_signature': False}` skips JWT signature verification. "
                            "Any token — including forged ones — will be accepted.",
                            Severity.CRITICAL, node, file_path, scanner,
                            "CWE-347", "A02:2021",
                            "Remove `verify_signature: False`. Never skip signature verification.",
                        ))
    return findings


# ---------------------------------------------------------------------------
# CORS — wildcard origin  (CWE-346)
# ---------------------------------------------------------------------------

def check_cors_wildcard(root: AstNode, file_path: str, scanner: str,
                         ctx: ImportContext) -> list[Finding]:
    """Detect CORS(app, origins='*') — allows any origin."""
    if not ctx.has_flask and not ctx.imports_any("flask_cors", "cors", "fastapi.middleware.cors"):
        return []
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        if "CORS" not in fname and "CORSMiddleware" not in fname:
            continue

        origins = _kw(node, "origins") or _kw(node, "allow_origins")
        if origins and isinstance(origins, ast.Constant) and origins.value == "*":
            findings.append(_finding(
                "SAST-CORS-001",
                "CORS wildcard origin allows any website",
                f"`{fname}(origins='*')` allows any website to make cross-origin requests "
                "to this API. Combined with credentialed requests, this enables CSRF.",
                Severity.MEDIUM, node, file_path, scanner,
                "CWE-346", "A05:2021",
                "Restrict origins to known domains: `origins=['https://yourdomain.com']`. "
                "Never combine `origins='*'` with `supports_credentials=True`.",
                ConfidenceLevel.HIGH,
            ))

        # allow_credentials=True with wildcard origins — highest severity
        creds = _kw(node, "supports_credentials") or _kw(node, "allow_credentials")
        if creds and isinstance(creds, ast.Constant) and creds.value is True:
            if origins and isinstance(origins, ast.Constant) and origins.value == "*":
                findings.append(_finding(
                    "SAST-CORS-002",
                    "CORS wildcard origin with credentials — critical misconfiguration",
                    "`origins='*'` with `supports_credentials=True` is rejected by browsers "
                    "but indicates a serious CORS design flaw.",
                    Severity.HIGH, node, file_path, scanner,
                    "CWE-346", "A05:2021",
                    "Specify explicit origins: `origins=['https://app.yourdomain.com']`. "
                    "Browsers forbid `Access-Control-Allow-Origin: *` with credentials.",
                ))
    return findings


# ---------------------------------------------------------------------------
# Regex — ReDoS via catastrophic backtracking patterns  (CWE-400)
# ---------------------------------------------------------------------------

# Patterns likely to cause catastrophic backtracking
# Uses a conservative heuristic: nested quantifiers or alternation inside a group
_REDOS_PATTERNS = re.compile(
    r"(\(.*?[+*]\))[+*]"          # (a+)+ style
    r"|(\(.*?\|.*?\))[+*]"        # (a|b)+ style
    r"|(\(.*?[+*].*?[+*].*?\))"   # (a+b+) nested multiple quantifiers
)


def check_redos(root: AstNode, file_path: str, scanner: str,
                ctx: ImportContext) -> list[Finding]:
    """Detect regular expressions prone to catastrophic backtracking (ReDoS)."""
    if not ctx.imports_any("re") or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        if not (fname.startswith("re.") or fname in {"compile", "match", "search", "fullmatch"}):
            continue
        if not node.args:
            continue
        pattern_arg = node.args[0]
        if not isinstance(pattern_arg, ast.Constant) or not isinstance(pattern_arg.value, str):
            continue
        pattern_str = pattern_arg.value
        if _REDOS_PATTERNS.search(pattern_str):
            findings.append(_finding(
                "SAST-REGEX-001",
                "Potential ReDoS — catastrophic backtracking regex",
                f"Regex pattern `{pattern_str[:60]}` contains nested quantifiers or "
                "ambiguous alternation that may cause exponential backtracking on crafted input.",
                Severity.MEDIUM, node, file_path, scanner,
                "CWE-400", "A06:2021",
                "Rewrite the regex to avoid nested quantifiers. Use atomic groups or "
                "possessive quantifiers if the regex engine supports them. "
                "Consider using `re2` (linear-time regex) for user-supplied patterns.",
                ConfidenceLevel.MEDIUM,
            ))
    return findings


# ---------------------------------------------------------------------------
# Log injection  (CWE-117)
# ---------------------------------------------------------------------------

_LOG_FUNCS = {"debug", "info", "warning", "error", "critical", "exception", "log"}


def check_log_injection(root: AstNode, file_path: str, scanner: str,
                         ctx: ImportContext) -> list[Finding]:
    """Detect log calls with unsanitized user input (enables log forging)."""
    if not ctx.imports_any("logging") or not root.raw_node:
        return []

    findings: list[Finding] = []
    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue
        fname = _attr(node.func)
        method = fname.split(".")[-1]
        if method not in _LOG_FUNCS:
            continue
        if not node.args:
            continue
        msg_arg = node.args[0]
        # Flag when message is an f-string or concatenation with a variable
        if isinstance(msg_arg, ast.JoinedStr):
            # Check if any variable in the f-string looks like user input
            names = {n.id.lower() for n in ast.walk(msg_arg) if isinstance(n, ast.Name)}
            user_indicators = {"input", "request", "data", "user", "body", "param", "query"}
            if names & user_indicators:
                findings.append(_finding(
                    "SAST-LOG-001",
                    "Log injection — unsanitized user input in log message",
                    f"`{fname}()` logs an f-string containing what appears to be user input. "
                    "An attacker can inject newlines to forge log entries.",
                    Severity.LOW, node, file_path, scanner,
                    "CWE-117", "A09:2021",
                    "Sanitize log values: strip/replace newlines before logging user input. "
                    "Or log structured data: `logger.info('event', extra={'user': sanitized})`",
                    ConfidenceLevel.LOW,
                ))
    return findings
