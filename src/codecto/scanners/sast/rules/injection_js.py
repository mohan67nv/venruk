"""
JavaScript/TypeScript SAST rules using tree-sitter node traversal.

Tree-sitter nodes for JS are text-based (no typed Python AST),
so we use text matching on node types and source text patterns.

Rule coverage:
  SAST-JS-SQLI-001   SQL injection via template literals / concatenation
  SAST-JS-CMD-001    Command injection (child_process exec/spawn with dynamic arg)
  SAST-JS-CMD-002    eval() with dynamic argument
  SAST-JS-PATH-001   Path traversal (fs.readFile / fs.writeFile with variable)
  SAST-JS-SSRF-001   SSRF (fetch / axios with dynamic URL)
  SAST-JS-XSS-001    DOM XSS (innerHTML / document.write with dynamic value)
  SAST-JS-HARDCODED-001  Hardcoded credentials in assignments
  SAST-JS-CRYPTO-001 Weak hash (crypto.createHash with md5/sha1)
"""

from __future__ import annotations

import re

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from codecto.parsers.base import AstNode

# ── Helpers ────────────────────────────────────────────────────────────────


def _loc(node: AstNode, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=node.start_line,
        end_line=node.end_line,
        start_col=node.start_col,
        end_col=node.end_col,
    )


def _text(node: AstNode) -> str:
    """Return decoded source text of a tree-sitter node."""
    raw = node.raw_node
    if raw is None:
        return ""
    text = raw.text
    if isinstance(text, bytes):
        return text.decode("utf-8", errors="replace")
    return str(text) if text is not None else ""


def _iter_nodes(root: AstNode):
    """Depth-first iteration over all tree-sitter AST nodes."""
    stack = [root]
    while stack:
        current = stack.pop()
        yield current
        raw = current.raw_node
        if raw is not None:
            for child in reversed(raw.children):
                # Wrap each child in AstNode
                child_node = AstNode(
                    type=child.type,
                    name=None,
                    start_line=child.start_point[0] + 1,
                    end_line=child.end_point[0] + 1,
                    start_col=child.start_point[1],
                    end_col=child.end_point[1],
                    raw_node=child,
                )
                stack.append(child_node)


def _node_text(raw_node, default: str = "") -> str:
    if raw_node is None:
        return default
    t = raw_node.text
    if isinstance(t, bytes):
        return t.decode("utf-8", errors="replace")
    return str(t) if t is not None else default


def _is_dynamic_js(node) -> bool:
    """
    Return True if a JS expression node is dynamic (not a simple string literal).
    We consider template literals, binary expressions, and identifiers as dynamic.
    """
    if node is None:
        return False
    t = node.type
    if t in ("string", "number", "true", "false", "null", "undefined"):
        return False
    return True


# ── SQL Injection ──────────────────────────────────────────────────────────

# Patterns that indicate dynamic SQL construction
_JS_SQL_PATTERN = re.compile(
    r"""(execute|query|run)\s*\(""",
    re.IGNORECASE,
)
_JS_TEMPLATE_LITERAL = re.compile(r"`[^`]*\$\{[^}]+\}[^`]*`")
_JS_STRING_CONCAT = re.compile(r"""["'][^"']*["']\s*\+\s*\w""")


def check_js_sql_injection(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None:
            continue
        if node.type not in ("call_expression",):
            continue

        source = _text(node)
        func_raw = node.raw_node.child_by_field_name("function")
        if func_raw is None:
            continue
        func_text = _node_text(func_raw)

        # Detect db.execute / db.query / conn.run calls
        if not re.search(r"\.(execute|query|run)\s*$", func_text, re.IGNORECASE):
            continue

        args_raw = node.raw_node.child_by_field_name("arguments")
        if args_raw is None or not args_raw.children:
            continue

        # First real argument
        arg_children = [c for c in args_raw.children if c.type not in ("(", ")", ",")]
        if not arg_children:
            continue
        first_arg = arg_children[0]

        if first_arg.type in ("template_string", "binary_expression"):
            findings.append(Finding(
                id="SAST-JS-SQLI-001",
                title="SQL Injection (JS) — dynamic SQL in query call",
                description=(
                    f"`{func_text}` called with a dynamic SQL string. "
                    "An attacker controlling the interpolated value can manipulate the query."
                ),
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=_loc(node, file_path),
                rule_id="SAST-JS-SQLI-001",
                scanner=scanner_name,
                cwe_id="CWE-89",
                owasp_id="A03:2021",
                fix_suggestion="Use parameterized queries: `db.query('SELECT … WHERE id = ?', [userId])`",
            ))

    return findings


# ── Command Injection ──────────────────────────────────────────────────────

_JS_CMD_FUNCS = {"exec", "execSync", "spawn", "spawnSync", "execFile", "execFileSync"}


def check_js_command_injection(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None or node.type != "call_expression":
            continue

        func_raw = node.raw_node.child_by_field_name("function")
        if func_raw is None:
            continue
        func_text = _node_text(func_raw)
        method = func_text.split(".")[-1]

        # eval() with dynamic argument
        if method == "eval":
            args_raw = node.raw_node.child_by_field_name("arguments")
            arg_children = [c for c in (args_raw.children if args_raw else [])
                            if c.type not in ("(", ")", ",")]
            if arg_children and _is_dynamic_js(arg_children[0]):
                findings.append(Finding(
                    id="SAST-JS-CMD-002",
                    title="Code Injection (JS) — eval() with dynamic argument",
                    description=(
                        "`eval()` called with a dynamic expression. "
                        "Attacker-supplied input enables arbitrary JavaScript execution."
                    ),
                    severity=Severity.CRITICAL,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=_loc(node, file_path),
                    rule_id="SAST-JS-CMD-002",
                    scanner=scanner_name,
                    cwe_id="CWE-95",
                    owasp_id="A03:2021",
                    fix_suggestion="Never pass user-controlled data to eval(). Use JSON.parse() for data.",
                ))

        # child_process.exec / spawn with dynamic first arg
        if method in _JS_CMD_FUNCS:
            args_raw = node.raw_node.child_by_field_name("arguments")
            arg_children = [c for c in (args_raw.children if args_raw else [])
                            if c.type not in ("(", ")", ",")]
            if arg_children and _is_dynamic_js(arg_children[0]):
                findings.append(Finding(
                    id="SAST-JS-CMD-001",
                    title=f"Command Injection (JS) — `{method}()` with dynamic command",
                    description=(
                        f"`{method}()` called with a dynamic argument. "
                        "Attacker-controlled input enables arbitrary OS command execution."
                    ),
                    severity=Severity.CRITICAL,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=_loc(node, file_path),
                    rule_id="SAST-JS-CMD-001",
                    scanner=scanner_name,
                    cwe_id="CWE-78",
                    owasp_id="A03:2021",
                    fix_suggestion=(
                        "Use `execFile` with a fixed executable and pass arguments as an array. "
                        "Validate and sanitize any user-supplied command components."
                    ),
                ))

    return findings


# ── Path Traversal ─────────────────────────────────────────────────────────

_JS_FS_FUNCS = {
    "readFile", "readFileSync", "writeFile", "writeFileSync",
    "readdir", "readdirSync", "unlink", "unlinkSync",
    "createReadStream", "createWriteStream",
}


def check_js_path_traversal(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None or node.type != "call_expression":
            continue

        func_raw = node.raw_node.child_by_field_name("function")
        if func_raw is None:
            continue
        func_text = _node_text(func_raw)
        method = func_text.split(".")[-1]

        if method not in _JS_FS_FUNCS:
            continue

        args_raw = node.raw_node.child_by_field_name("arguments")
        arg_children = [c for c in (args_raw.children if args_raw else [])
                        if c.type not in ("(", ")", ",")]

        if arg_children and arg_children[0].type == "identifier":
            findings.append(Finding(
                id="SAST-JS-PATH-001",
                title=f"Path Traversal (JS) — `{method}()` with variable path",
                description=(
                    f"`{method}()` called with a variable path argument. "
                    "An attacker can supply `../../etc/passwd` to read arbitrary files."
                ),
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.MEDIUM,
                location=_loc(node, file_path),
                rule_id="SAST-JS-PATH-001",
                scanner=scanner_name,
                cwe_id="CWE-22",
                owasp_id="A01:2021",
                fix_suggestion=(
                    "Use `path.resolve()` and verify the result starts with the allowed base directory."
                ),
            ))

    return findings


# ── SSRF ───────────────────────────────────────────────────────────────────

_JS_HTTP_FUNCS = {"fetch", "get", "post", "put", "delete", "request", "axios"}


def check_js_ssrf(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None or node.type != "call_expression":
            continue

        func_raw = node.raw_node.child_by_field_name("function")
        if func_raw is None:
            continue
        func_text = _node_text(func_raw)
        method = func_text.split(".")[-1]

        if method not in _JS_HTTP_FUNCS:
            continue

        args_raw = node.raw_node.child_by_field_name("arguments")
        arg_children = [c for c in (args_raw.children if args_raw else [])
                        if c.type not in ("(", ")", ",")]

        if arg_children and arg_children[0].type in ("identifier", "template_string", "binary_expression"):
            findings.append(Finding(
                id="SAST-JS-SSRF-001",
                title=f"SSRF (JS) — `{method}()` with dynamic URL",
                description=(
                    f"`{method}()` called with a dynamic URL. "
                    "An attacker can route requests to internal services or metadata endpoints."
                ),
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.MEDIUM,
                location=_loc(node, file_path),
                rule_id="SAST-JS-SSRF-001",
                scanner=scanner_name,
                cwe_id="CWE-918",
                owasp_id="A10:2021",
                fix_suggestion="Validate URLs against an explicit host allowlist before making HTTP requests.",
            ))

    return findings


# ── DOM XSS ────────────────────────────────────────────────────────────────

_XSS_SINKS = {"innerHTML", "outerHTML", "insertAdjacentHTML", "write", "writeln"}


def check_js_xss(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None:
            continue

        # Assignment expressions: element.innerHTML = userInput
        if node.type == "assignment_expression":
            left_raw = node.raw_node.child_by_field_name("left")
            right_raw = node.raw_node.child_by_field_name("right")
            if left_raw and right_raw:
                left_text = _node_text(left_raw)
                prop = left_text.split(".")[-1]
                if prop in _XSS_SINKS and _is_dynamic_js(right_raw):
                    findings.append(Finding(
                        id="SAST-JS-XSS-001",
                        title=f"DOM XSS (JS) — `{prop}` assigned dynamic value",
                        description=(
                            f"`{prop}` assigned a dynamic value. "
                            "Unescaped user-controlled HTML enables cross-site scripting."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=_loc(node, file_path),
                        rule_id="SAST-JS-XSS-001",
                        scanner=scanner_name,
                        cwe_id="CWE-79",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Use `textContent` instead of `innerHTML`, or sanitize HTML with DOMPurify."
                        ),
                    ))

        # document.write(userInput)
        if node.type == "call_expression":
            func_raw = node.raw_node.child_by_field_name("function")
            if func_raw and _node_text(func_raw) in {"document.write", "document.writeln"}:
                args_raw = node.raw_node.child_by_field_name("arguments")
                arg_children = [c for c in (args_raw.children if args_raw else [])
                                if c.type not in ("(", ")", ",")]
                if arg_children and _is_dynamic_js(arg_children[0]):
                    findings.append(Finding(
                        id="SAST-JS-XSS-001",
                        title="DOM XSS (JS) — document.write() with dynamic content",
                        description=(
                            "`document.write()` called with dynamic content. "
                            "Unescaped user input enables cross-site scripting."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=_loc(node, file_path),
                        rule_id="SAST-JS-XSS-001",
                        scanner=scanner_name,
                        cwe_id="CWE-79",
                        owasp_id="A03:2021",
                        fix_suggestion="Avoid document.write(). Use safe DOM methods like createElement/textContent.",
                    ))

    return findings


# ── Hardcoded Credentials ──────────────────────────────────────────────────

_JS_SECRET_KEYWORDS = re.compile(
    r"""(password|passwd|secret|token|api_key|apikey|private_key|client_secret)""",
    re.IGNORECASE,
)
_JS_STRING_VALUE = re.compile(r"""^['"`][A-Za-z0-9!@#$%^&*\-_+=/.]{8,}['"`]$""")


def check_js_hardcoded_credentials(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None:
            continue

        # Variable declarations: const password = "hunter2"
        if node.type in ("variable_declarator", "assignment_expression"):
            left_raw = node.raw_node.child_by_field_name("name") or node.raw_node.child_by_field_name("left")
            right_raw = node.raw_node.child_by_field_name("value") or node.raw_node.child_by_field_name("right")

            if left_raw and right_raw:
                var_name = _node_text(left_raw)
                if _JS_SECRET_KEYWORDS.search(var_name):
                    val_text = _node_text(right_raw).strip()
                    if right_raw.type in ("string", "template_string") and _JS_STRING_VALUE.match(val_text):
                        findings.append(Finding(
                            id="SAST-JS-HARDCODED-001",
                            title=f"Hardcoded Credential (JS) — `{var_name}`",
                            description=(
                                f"`{var_name}` is assigned a hardcoded string literal. "
                                "Credentials in source code are exposed in version control."
                            ),
                            severity=Severity.HIGH,
                            category=FindingCategory.SECURITY,
                            confidence=ConfidenceLevel.HIGH,
                            location=_loc(node, file_path),
                            rule_id="SAST-JS-HARDCODED-001",
                            scanner=scanner_name,
                            cwe_id="CWE-798",
                            owasp_id="A07:2021",
                            fix_suggestion=(
                                f"Load `{var_name}` from environment: `process.env.{var_name.upper()}`"
                            ),
                        ))

    return findings


# ── Weak Cryptography ──────────────────────────────────────────────────────

_WEAK_JS_HASHES = {"md5", "sha1", "sha-1"}


def check_js_weak_cryptography(root: AstNode, file_path: str, scanner_name: str) -> list[Finding]:
    findings = []
    for node in _iter_nodes(root):
        if node.raw_node is None or node.type != "call_expression":
            continue

        func_raw = node.raw_node.child_by_field_name("function")
        if func_raw is None:
            continue
        func_text = _node_text(func_raw)

        # crypto.createHash('md5') / crypto.createHash('sha1')
        if "createHash" not in func_text:
            continue

        args_raw = node.raw_node.child_by_field_name("arguments")
        arg_children = [c for c in (args_raw.children if args_raw else [])
                        if c.type not in ("(", ")", ",")]
        if not arg_children:
            continue

        algo_text = _node_text(arg_children[0]).strip("'\"` ")
        if algo_text.lower() in _WEAK_JS_HASHES:
            findings.append(Finding(
                id="SAST-JS-CRYPTO-001",
                title=f"Weak Hash (JS) — crypto.createHash('{algo_text}')",
                description=(
                    f"`crypto.createHash('{algo_text}')` uses a broken hash algorithm. "
                    "MD5 and SHA-1 are vulnerable to collision attacks."
                ),
                severity=Severity.MEDIUM,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=_loc(node, file_path),
                rule_id="SAST-JS-CRYPTO-001",
                scanner=scanner_name,
                cwe_id="CWE-327",
                owasp_id="A02:2021",
                fix_suggestion="Use `crypto.createHash('sha256')` or `crypto.createHash('sha3-256')`.",
            ))

    return findings
