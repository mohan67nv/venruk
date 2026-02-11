"""
Injection rules — SQL, Command, Path Traversal, SSRF, XXE, Open Redirect.

Rule IDs follow the pattern SAST-<CATEGORY>-<NNN>.
Every rule emits at most one Finding per call site.
"""

from __future__ import annotations

import ast

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from codecto.parsers.base import AstNode, ParserProtocol

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _location(node: ast.AST, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        start_col=getattr(node, "col_offset", 0),
        end_col=getattr(node, "end_col_offset", 0),
    )


def _is_dynamic(node: ast.expr) -> bool:
    """Return True when the expression is not a plain string/bytes constant."""
    return not isinstance(node, ast.Constant)


def _func_name(call: ast.Call) -> str | None:
    """Extract the bare function or method name from a Call node."""
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _full_attr(call: ast.Call) -> str:
    """Return 'module.method' or just 'method' for a call node."""
    func = call.func
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name):
            return f"{func.value.id}.{func.attr}"
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


# ---------------------------------------------------------------------------
# SQL Injection  (CWE-89 / OWASP A03)
# ---------------------------------------------------------------------------

# Method names that accept raw SQL
_SQL_SINK_METHODS = {
    "execute", "executemany", "executescript",
    "raw", "query",          # Django ORM raw query
}

# SQLAlchemy text() / TextClause patterns
_SQLALCHEMY_TEXT_FUNCS = {"text"}


def _is_injectable_string(node: ast.expr) -> bool:
    """True when the expression is a dynamic string (f-string, %-format, .format, concat)."""
    if isinstance(node, ast.JoinedStr):               # f"... {var} ..."
        return True
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, (ast.Mod, ast.Add)):   # "..." % var  or  "..." + var
            return True
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr == "format":
            return True
    return False


def check_sql_injection(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect SQL injection: dynamic strings passed to SQL execution sinks."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    seen: set[int] = set()

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        name = _func_name(node)
        full = _full_attr(node)

        # Pattern 1 — cursor/session .execute() with dynamic SQL
        if name in _SQL_SINK_METHODS and node.args:
            arg = node.args[0]
            if _is_injectable_string(arg):
                line = getattr(node, "lineno", 1)
                if line not in seen:
                    seen.add(line)
                    findings.append(Finding(
                        id="SAST-SQLI-001",
                        title="SQL Injection — dynamic SQL string",
                        description=(
                            f"Dynamic string passed to `{name}()`. "
                            "An attacker controlling the interpolated value can manipulate the query."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_location(node, file_path),
                        rule_id="SAST-SQLI-001",
                        scanner=scanner_name,
                        cwe_id="CWE-89",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Use parameterized queries: `cursor.execute('SELECT … WHERE id = ?', (user_id,))`"
                        ),
                    ))

        # Pattern 2 — SQLAlchemy text() with dynamic content
        if name in _SQLALCHEMY_TEXT_FUNCS and node.args:
            arg = node.args[0]
            if _is_injectable_string(arg):
                line = getattr(node, "lineno", 1)
                if line not in seen:
                    seen.add(line)
                    findings.append(Finding(
                        id="SAST-SQLI-002",
                        title="SQL Injection — SQLAlchemy text() with dynamic SQL",
                        description=(
                            "Dynamic string passed to `sqlalchemy.text()`. "
                            "Use `text()` with `:param` placeholders and `bindparams`."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_location(node, file_path),
                        rule_id="SAST-SQLI-002",
                        scanner=scanner_name,
                        cwe_id="CWE-89",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Use: `db.execute(text('SELECT … WHERE id = :id'), {'id': user_id})`"
                        ),
                    ))

        # Pattern 3 — Django ORM .raw() / .extra() with dynamic SQL
        if name in {"raw", "extra"} and node.args:
            arg = node.args[0]
            if _is_injectable_string(arg):
                line = getattr(node, "lineno", 1)
                if line not in seen:
                    seen.add(line)
                    findings.append(Finding(
                        id="SAST-SQLI-003",
                        title="SQL Injection — Django ORM raw query with dynamic SQL",
                        description=(
                            f"Dynamic string passed to Django ORM `.{name}()`. "
                            "Use parameterized `params` argument instead."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_location(node, file_path),
                        rule_id="SAST-SQLI-003",
                        scanner=scanner_name,
                        cwe_id="CWE-89",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Use: `Model.objects.raw('SELECT … WHERE id = %s', [user_id])`"
                        ),
                    ))

    return findings


# ---------------------------------------------------------------------------
# Command Injection  (CWE-78 / OWASP A03)
# ---------------------------------------------------------------------------

# (module, method/func) pairs that execute shell commands
_CMD_SINKS: set[tuple[str, str]] = {
    ("os", "system"),
    ("os", "popen"),
    ("os", "spawn"),
    ("os", "spawnl"),
    ("os", "spawnle"),
    ("os", "spawnlp"),
    ("os", "spawnlpe"),
    ("os", "spawnv"),
    ("os", "spawnve"),
    ("os", "spawnvp"),
    ("os", "spawnvpe"),
    ("subprocess", "Popen"),
    ("subprocess", "run"),
    ("subprocess", "call"),
    ("subprocess", "check_call"),
    ("subprocess", "check_output"),
    ("subprocess", "getoutput"),
    ("subprocess", "getstatusoutput"),
}

# Standalone dangerous function names (eval, exec, compile)
_CODE_EXEC_NAMES = {"eval", "exec", "compile", "__import__"}


def _has_shell_true(call: ast.Call) -> bool:
    """Return True if shell=True keyword argument is present."""
    for kw in call.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
            return True
    return False


def check_command_injection(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect command injection through OS/subprocess sinks and code execution functions."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        full = _full_attr(node)
        name = _func_name(node)

        # Pattern 1 — subprocess/os with dynamic first arg and/or shell=True
        for mod, meth in _CMD_SINKS:
            if full == f"{mod}.{meth}" or (name == meth):
                # shell=True alone is a medium-confidence issue
                if _has_shell_true(node):
                    first_arg_dynamic = node.args and _is_dynamic(node.args[0])
                    conf = ConfidenceLevel.HIGH if first_arg_dynamic else ConfidenceLevel.MEDIUM
                    findings.append(Finding(
                        id="SAST-CMD-002",
                        title=f"Command Injection — `{full}` with shell=True",
                        description=(
                            f"`{full}` called with `shell=True`. "
                            "If the command argument contains user input this allows arbitrary shell execution."
                        ),
                        severity=Severity.CRITICAL,
                        category=FindingCategory.SECURITY,
                        confidence=conf,
                        location=_location(node, file_path),
                        rule_id="SAST-CMD-002",
                        scanner=scanner_name,
                        cwe_id="CWE-78",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Use `shell=False` and pass the command as a list: "
                            "`subprocess.run(['ls', '-la'], shell=False)`"
                        ),
                    ))
                elif node.args and _is_dynamic(node.args[0]):
                    findings.append(Finding(
                        id="SAST-CMD-001",
                        title=f"Command Injection — `{full}` with dynamic argument",
                        description=(
                            f"Dynamic argument passed to `{full}`. "
                            "Attacker-controlled input reaching this call enables OS command execution."
                        ),
                        severity=Severity.CRITICAL,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=_location(node, file_path),
                        rule_id="SAST-CMD-001",
                        scanner=scanner_name,
                        cwe_id="CWE-78",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Pass commands as a list with `shell=False`. "
                            "Validate and allowlist any user-supplied values."
                        ),
                    ))
                break

        # Pattern 2 — eval / exec with dynamic expression
        if name in _CODE_EXEC_NAMES and node.args and _is_dynamic(node.args[0]):
            findings.append(Finding(
                id="SAST-CMD-003",
                title=f"Code Injection — `{name}()` with dynamic expression",
                description=(
                    f"`{name}()` called with a non-constant argument. "
                    "Executing user-supplied code grants full interpreter access to an attacker."
                ),
                severity=Severity.CRITICAL,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=_location(node, file_path),
                rule_id="SAST-CMD-003",
                scanner=scanner_name,
                cwe_id="CWE-95",
                owasp_id="A03:2021",
                fix_suggestion=(
                    f"Avoid `{name}()` with user-controlled input entirely. "
                    "Use a safe alternative (e.g., `ast.literal_eval` for data parsing)."
                ),
            ))

    return findings


# ---------------------------------------------------------------------------
# Path Traversal  (CWE-22 / OWASP A01)
# ---------------------------------------------------------------------------

_PATH_OPEN_NAMES = {"open", "read_text", "write_text", "read_bytes", "write_bytes"}
_PATH_SINKS: set[tuple[str, str]] = {
    ("os.path", "join"),
    ("pathlib", "Path"),
    ("shutil", "copy"),
    ("shutil", "move"),
    ("shutil", "rmtree"),
}


def check_path_traversal(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect path traversal: user-controlled paths passed to file I/O sinks."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        name = _func_name(node)
        full = _full_attr(node)

        # open() / Path.open() with a dynamic argument
        if name in _PATH_OPEN_NAMES and node.args and _is_dynamic(node.args[0]):
            # Heuristic: flag when the argument is a variable, not a plain string
            arg = node.args[0]
            if isinstance(arg, ast.Name):  # open(user_path) — clearly dynamic variable
                findings.append(Finding(
                    id="SAST-PATH-001",
                    title="Path Traversal — dynamic path in file open",
                    description=(
                        f"`{name}()` called with a variable path. "
                        "An attacker supplying `../../etc/passwd` can read arbitrary files."
                    ),
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=_location(node, file_path),
                    rule_id="SAST-PATH-001",
                    scanner=scanner_name,
                    cwe_id="CWE-22",
                    owasp_id="A01:2021",
                    fix_suggestion=(
                        "Resolve and validate the path against an allowed base directory: "
                        "`safe = base.resolve() / user_input; safe.resolve().relative_to(base.resolve())`"
                    ),
                ))

        # os.path.join / shutil.* with dynamic first argument that looks user-supplied
        for mod, meth in _PATH_SINKS:
            if (full == f"{mod}.{meth}" or name == meth) and node.args:
                first = node.args[0]
                if isinstance(first, ast.Name):
                    findings.append(Finding(
                        id="SAST-PATH-002",
                        title=f"Path Traversal — dynamic path in `{full}`",
                        description=(
                            f"`{full}` called with a dynamic first argument. "
                            "Unsanitized user input can traverse outside the intended directory."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=_location(node, file_path),
                        rule_id="SAST-PATH-002",
                        scanner=scanner_name,
                        cwe_id="CWE-22",
                        owasp_id="A01:2021",
                        fix_suggestion=(
                            "Validate the resolved path stays within an allowed directory using `Path.resolve()`."
                        ),
                    ))
                    break

    return findings


# ---------------------------------------------------------------------------
# SSRF — Server-Side Request Forgery  (CWE-918 / OWASP A10)
# ---------------------------------------------------------------------------

_HTTP_SINKS = {
    "get", "post", "put", "delete", "patch", "head", "options",
    "request", "urlopen", "urlretrieve",
}

_HTTP_MODULES = {"requests", "httpx", "aiohttp", "urllib", "urllib2", "urllib3", "http"}


def check_ssrf(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect SSRF: user-controlled URLs passed to HTTP request functions."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        name = _func_name(node)
        full = _full_attr(node)

        if name in _HTTP_SINKS and node.args:
            url_arg = node.args[0]
            # Flag when URL is not a plain string constant
            if _is_dynamic(url_arg) and isinstance(url_arg, (ast.Name, ast.JoinedStr, ast.BinOp)):
                findings.append(Finding(
                    id="SAST-SSRF-001",
                    title=f"SSRF — dynamic URL in `{full or name}()`",
                    description=(
                        f"A dynamic URL is passed to `{full or name}()`. "
                        "If attacker-controlled, this enables requests to internal services, "
                        "cloud metadata endpoints (169.254.169.254), or arbitrary external hosts."
                    ),
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=_location(node, file_path),
                    rule_id="SAST-SSRF-001",
                    scanner=scanner_name,
                    cwe_id="CWE-918",
                    owasp_id="A10:2021",
                    fix_suggestion=(
                        "Validate URLs against an explicit allowlist of permitted hosts. "
                        "Block private IP ranges (10.x, 172.16-31.x, 192.168.x, 169.254.x)."
                    ),
                ))

    return findings


# ---------------------------------------------------------------------------
# Insecure Deserialization  (CWE-502 / OWASP A08)
# ---------------------------------------------------------------------------

_DESER_SINKS: dict[str, str] = {
    "loads":         "pickle / yaml / marshal",
    "load":          "pickle / yaml / marshal",
    "Unpickler":     "pickle",
    "load_npz":      "numpy",
    "frombuffer":    "pickle / numpy",
}

_UNSAFE_YAML_LOAD = "load"    # yaml.load without Loader=yaml.SafeLoader
_SAFE_YAML_LOADERS = {"SafeLoader", "CSafeLoader"}


def check_insecure_deserialization(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect use of pickle.loads, yaml.load (without SafeLoader), marshal.loads."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        full = _full_attr(node)

        # pickle.loads / pickle.load — always unsafe with untrusted input
        if full in {"pickle.loads", "pickle.load", "marshal.loads", "marshal.load"}:
            findings.append(Finding(
                id="SAST-DESER-001",
                title=f"Insecure Deserialization — `{full}`",
                description=(
                    f"`{full}` deserializes arbitrary Python objects. "
                    "Passing attacker-controlled data to this function enables remote code execution."
                ),
                severity=Severity.CRITICAL,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=_location(node, file_path),
                rule_id="SAST-DESER-001",
                scanner=scanner_name,
                cwe_id="CWE-502",
                owasp_id="A08:2021",
                fix_suggestion=(
                    "Never deserialize untrusted data with pickle/marshal. "
                    "Use JSON, msgpack, or a schema-validated format instead."
                ),
            ))

        # yaml.load without a safe Loader
        if full == "yaml.load":
            # Check if Loader=yaml.SafeLoader is provided
            loader_safe = False
            for kw in node.keywords:
                if kw.arg == "Loader":
                    val = kw.value
                    if isinstance(val, ast.Attribute) and val.attr in _SAFE_YAML_LOADERS:
                        loader_safe = True
                    elif isinstance(val, ast.Name) and val.id in _SAFE_YAML_LOADERS:
                        loader_safe = True
            if not loader_safe:
                findings.append(Finding(
                    id="SAST-DESER-002",
                    title="Insecure Deserialization — yaml.load() without SafeLoader",
                    description=(
                        "`yaml.load()` without `Loader=yaml.SafeLoader` can deserialize "
                        "arbitrary Python objects, enabling remote code execution."
                    ),
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=_location(node, file_path),
                    rule_id="SAST-DESER-002",
                    scanner=scanner_name,
                    cwe_id="CWE-502",
                    owasp_id="A08:2021",
                    fix_suggestion=(
                        "Use `yaml.safe_load(data)` or `yaml.load(data, Loader=yaml.SafeLoader)`."
                    ),
                ))

    return findings


# ---------------------------------------------------------------------------
# XXE — XML External Entity  (CWE-611 / OWASP A05)
# ---------------------------------------------------------------------------

_XML_PARSE_FUNCS = {
    "parse", "fromstring", "parseString", "parseFile",
    "XML", "fromstringlist",
}

_SAFE_XML_MODULES = {
    "defusedxml",
}


def check_xxe(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect XML parsing with stdlib parsers that are vulnerable to XXE by default."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    # Look for imports of vulnerable XML modules
    imported_modules: set[str] = set()
    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported_modules.add(node.module)

    # Check whether any defusedxml import is present
    has_defusedxml = any("defusedxml" in m for m in imported_modules)

    vulnerable_xml_modules = {
        "xml.etree.ElementTree",
        "xml.etree.cElementTree",
        "xml.dom.minidom",
        "xml.dom.pulldom",
        "xml.sax",
        "lxml.etree",
    }

    uses_vulnerable = any(m in imported_modules for m in vulnerable_xml_modules)

    if uses_vulnerable and not has_defusedxml:
        # Find the actual parse call sites
        for node in ast.walk(root.raw_node):
            if not isinstance(node, ast.Call):
                continue
            name = _func_name(node)
            full = _full_attr(node)
            if name in _XML_PARSE_FUNCS and node.args and _is_dynamic(node.args[0]):
                findings.append(Finding(
                    id="SAST-XXE-001",
                    title=f"XXE — `{full or name}()` with stdlib XML parser",
                    description=(
                        f"`{full or name}()` is called with a dynamic argument using a stdlib XML parser. "
                        "Python's built-in XML parsers are vulnerable to XXE and Billion Laughs attacks "
                        "unless explicitly hardened."
                    ),
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=_location(node, file_path),
                    rule_id="SAST-XXE-001",
                    scanner=scanner_name,
                    cwe_id="CWE-611",
                    owasp_id="A05:2021",
                    fix_suggestion=(
                        "Use `defusedxml` as a drop-in replacement: `import defusedxml.ElementTree as ET`. "
                        "Or disable external entity processing explicitly before parsing."
                    ),
                ))

    return findings


# ---------------------------------------------------------------------------
# Open Redirect  (CWE-601 / OWASP A01)
# ---------------------------------------------------------------------------

_REDIRECT_FUNC_NAMES = {"redirect", "HttpResponseRedirect", "HTTPFound", "found"}


def check_open_redirect(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> list[Finding]:
    """Detect open redirects: user-controlled URLs passed to redirect functions."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []

    for node in ast.walk(root.raw_node):
        if not isinstance(node, ast.Call):
            continue

        name = _func_name(node)
        if name in _REDIRECT_FUNC_NAMES and node.args:
            url_arg = node.args[0]
            # Match direct variable OR string concatenation / f-string
            if isinstance(url_arg, (ast.Name, ast.JoinedStr, ast.BinOp)):
                findings.append(Finding(
                    id="SAST-REDIR-001",
                    title=f"Open Redirect — `{name}()` with dynamic URL",
                    description=(
                        f"`{name}()` is called with a dynamic URL variable. "
                        "An attacker can supply an external URL to redirect users to a phishing site."
                    ),
                    severity=Severity.MEDIUM,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=_location(node, file_path),
                    rule_id="SAST-REDIR-001",
                    scanner=scanner_name,
                    cwe_id="CWE-601",
                    owasp_id="A01:2021",
                    fix_suggestion=(
                        "Validate redirect URLs against an allowlist of safe hosts. "
                        "Use `urllib.parse.urlparse` to extract and check the hostname before redirecting."
                    ),
                ))

    return findings
