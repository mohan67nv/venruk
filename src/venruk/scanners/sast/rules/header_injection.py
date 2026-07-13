"""
HTTP response header injection rules — CC-HDR-001…004.

Detects user-controlled values written to response headers, cookies, or
Location headers where CRLF injection or header smuggling is possible.
"""

from __future__ import annotations

import ast

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext

_USER_INDICATORS = {
    "request", "req", "input", "data", "user", "body", "param", "params",
    "query", "form", "headers", "args", "values", "json", "post", "get",
    "payload", "token", "session",
}

_SENSITIVE_HEADER_NAMES = {
    "location", "set-cookie", "cookie", "refresh", "content-type",
    "x-forwarded-for", "link",
}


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
    sev: Severity,
    node: ast.AST,
    fp: str,
    sc: str,
    cwe: str,
    owasp: str,
    fix: str,
    conf: ConfidenceLevel = ConfidenceLevel.HIGH,
) -> Finding:
    return Finding(
        id=rule_id,
        title=title,
        description=desc,
        severity=sev,
        category=FindingCategory.SECURITY,
        confidence=conf,
        location=_loc(node, fp),
        rule_id=rule_id,
        scanner=sc,
        cwe_id=cwe,
        owasp_id=owasp,
        fix_suggestion=fix,
    )


def _names_in_expr(node: ast.expr) -> set[str]:
    return {n.id.lower() for n in ast.walk(node) if isinstance(n, ast.Name)}


def _is_dynamic(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return False
    if isinstance(node, (ast.JoinedStr, ast.BinOp, ast.Call, ast.Subscript, ast.Attribute)):
        return True
    if isinstance(node, ast.Name):
        return True
    return False


def _user_controlled(node: ast.expr) -> bool:
    if not _is_dynamic(node):
        return False
    if isinstance(node, ast.Name):
        return node.id.lower() in _USER_INDICATORS
    names = _names_in_expr(node)
    if names & _USER_INDICATORS:
        return True
    return isinstance(node, (ast.JoinedStr, ast.BinOp))


def _attr_chain(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        base = _attr_chain(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _header_name_from_subscript(node: ast.Subscript) -> str | None:
    sl = node.slice
    if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
        return sl.value.lower()
    return None


def check_header_injection(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """CC-HDR-001…004 — response header / cookie injection."""
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()

    def emit(rule_id: str, title: str, desc: str, node: ast.AST, fix: str) -> None:
        key = (getattr(node, "lineno", 0), rule_id)
        if key in seen:
            return
        seen.add(key)
        findings.append(
            _finding(
                rule_id,
                title,
                desc,
                Severity.HIGH,
                node,
                file_path,
                scanner,
                "CWE-113",
                "A03:2021",
                fix,
            )
        )

    for node in ast.walk(root.raw_node):
        # CC-HDR-001 — response.headers[...] = user-controlled
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Subscript):
                    chain = _attr_chain(target.value)
                    if chain.endswith(".headers") or chain.endswith("headers"):
                        if _user_controlled(node.value):
                            hname = _header_name_from_subscript(target) or "header"
                            emit(
                                "CC-HDR-001",
                                "Header injection — user input in response header",
                                f"User-controlled value assigned to `{hname}` response header. "
                                "Attackers can inject CRLF sequences to smuggle headers.",
                                node,
                                "Validate and encode header values; use framework-safe redirect APIs.",
                            )

        if not isinstance(node, ast.Call):
            continue

        fname = _attr_chain(node.func)

        # CC-HDR-002 — add_header / set_header with dynamic sensitive header
        if fname.endswith(".add_header") or fname.endswith(".set_header") or fname == "add_header":
            if len(node.args) >= 2 and _user_controlled(node.args[1]):
                hname = ""
                if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    hname = node.args[0].value.lower()
                if not hname or hname in _SENSITIVE_HEADER_NAMES:
                    emit(
                        "CC-HDR-002",
                        "Header injection — dynamic value in sensitive response header",
                        f"`{fname}()` sets a header from user-controlled input. "
                        "CRLF injection can forge Set-Cookie or Location headers.",
                        node,
                        "Allowlist header values; strip \\r and \\n from untrusted input.",
                    )

        # CC-HDR-003 — set_cookie with user-controlled value
        if fname.endswith(".set_cookie") or fname == "set_cookie":
            value_arg = node.args[1] if len(node.args) > 1 else None
            if value_arg is None:
                for kw in node.keywords:
                    if kw.arg == "value" and kw.value:
                        value_arg = kw.value
                        break
            if value_arg and _user_controlled(value_arg):
                emit(
                    "CC-HDR-003",
                    "Header injection — user input in Set-Cookie value",
                    "`set_cookie()` uses user-controlled data in the cookie value. "
                    "Attackers may inject cookie attributes or split headers via CRLF.",
                    node,
                    "Never reflect raw user input in cookie values; use opaque server-side session IDs.",
                )

        # CC-HDR-004 — Response(headers={...}) with dynamic values
        if fname.endswith("Response") or fname in {"Response", "JSONResponse", "HTMLResponse"}:
            headers_kw = None
            for kw in node.keywords:
                if kw.arg == "headers":
                    headers_kw = kw.value
                    break
            if headers_kw and isinstance(headers_kw, ast.Dict):
                for val in headers_kw.values:
                    if val and _user_controlled(val):
                        emit(
                            "CC-HDR-004",
                            "Header injection — user input in Response headers mapping",
                            "Response constructor passes user-controlled data into the headers dict.",
                            node,
                            "Build headers from fixed keys with validated, encoded values only.",
                        )
                        break

    return findings
