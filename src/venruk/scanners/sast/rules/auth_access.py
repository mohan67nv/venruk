"""
Authentication and authorization rules — CC-AUTH-001…010.

Covers missing route auth, IDOR patterns, broken access control, and
insecure session cookie flags. CRITICAL findings set reachability_hook metadata
for GA-3A ranking.
"""

from __future__ import annotations

import ast
import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext

_AUTH_DECORATORS = {
    "login_required",
    "requires_auth",
    "authenticated",
    "auth_required",
    "jwt_required",
    "token_required",
    "permission_required",
    "roles_required",
    "roles_accepted",
    "requires_roles",
    "require_auth",
    "staff_member_required",
    "superuser_required",
    "user_passes_test",
    "authorize",
    "authenticated_user",
}

_ADMIN_DECORATORS = _AUTH_DECORATORS | {
    "admin_required",
    "requires_admin",
    "is_admin",
    "staff_member_required",
    "superuser_required",
}

_FASTAPI_AUTH_DEPENDS = {
    "get_current_user",
    "get_current_active_user",
    "get_current_user_optional",
    "oauth2_scheme",
    "verify_token",
    "require_user",
    "require_admin",
}

_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

_REQUEST_ROOTS = {"request", "req", "self.request"}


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
    *,
    conf: ConfidenceLevel = ConfidenceLevel.HIGH,
    reachability_hook: bool = False,
) -> Finding:
    meta: dict[str, object] = {}
    if reachability_hook or sev == Severity.CRITICAL:
        meta["reachability_hook"] = True
        meta["auth_surface"] = True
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
        metadata=meta,
    )


def _decorator_names(func: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    names: set[str] = set()
    for dec in func.decorator_list:
        if isinstance(dec, ast.Name):
            names.add(dec.id)
        elif isinstance(dec, ast.Call):
            fn = dec.func
            if isinstance(fn, ast.Name):
                names.add(fn.id)
            elif isinstance(fn, ast.Attribute):
                names.add(fn.attr)
        elif isinstance(dec, ast.Attribute):
            names.add(dec.attr)
    return names


def _route_methods(dec: ast.expr) -> set[str]:
    methods: set[str] = set()
    if not isinstance(dec, ast.Call):
        return methods
    for kw in dec.keywords:
        if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
            for elt in kw.value.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    methods.add(elt.value.upper())
    if isinstance(dec.func, ast.Attribute) and dec.func.attr.lower() in {
        "post",
        "put",
        "patch",
        "delete",
    }:
        methods.add(dec.func.attr.upper())
    return methods


def _is_route_decorator(dec: ast.expr) -> bool:
    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
        return dec.func.attr in {"route", "get", "post", "put", "patch", "delete", "api_route"}
    return False


def _route_path(dec: ast.expr) -> str:
    if isinstance(dec, ast.Call) and dec.args:
        first = dec.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value.lower()
    return ""


def _has_auth_decorator(names: set[str]) -> bool:
    return bool(names & _AUTH_DECORATORS)


def _has_admin_decorator(names: set[str]) -> bool:
    return bool(names & _ADMIN_DECORATORS)


def _fastapi_has_auth_dep(func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for arg in func.args.args + func.args.kwonlyargs:
        if not arg.annotation:
            continue
        ann = ast.unparse(arg.annotation) if hasattr(ast, "unparse") else ""
        if any(token in ann for token in _FASTAPI_AUTH_DEPENDS):
            return True
    defaults = func.args.defaults + func.args.kw_defaults
    for default in defaults:
        if default is None:
            continue
        src = ast.unparse(default) if hasattr(ast, "unparse") else ""
        if "Depends" in src and any(t in src for t in _FASTAPI_AUTH_DEPENDS):
            return True
    return False


def _names_in(node: ast.expr) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _is_request_driven(node: ast.expr) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            if n.value.id in _REQUEST_ROOTS and n.attr in {
                "args",
                "form",
                "json",
                "data",
                "GET",
                "POST",
                "values",
                "query_params",
                "cookies",
            }:
                return True
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute):
            if isinstance(n.value.value, ast.Name) and n.value.value.id in _REQUEST_ROOTS:
                return True
    return False


def _is_idor_lookup(call: ast.Call) -> bool:
    if not isinstance(call.func, ast.Attribute):
        return False
    method = call.func.attr
    if method not in {"get", "filter", "filter_by", "get_object_or_404"}:
        return False
    chain = _attr_chain(call.func)
    idor_markers = (".query", ".objects", "session.query", "Session")
    if not any(m in chain for m in idor_markers):
        return False
    if not call.args and not call.keywords:
        return False
    for arg in call.args:
        if _is_request_driven(arg):
            return True
    for kw in call.keywords:
        if kw.arg in {"id", "pk", "uuid", "user_id", "object_id"} and kw.value and _is_request_driven(kw.value):
            return True
        if kw.value and _is_request_driven(kw.value):
            return True
    return False


def _attr_chain(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_attr_chain(node.value)}.{node.attr}"
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _check_missing_route_auth(
    root: ast.AST, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names = _decorator_names(node)
        if _has_auth_decorator(names):
            continue
        for dec in node.decorator_list:
            if not _is_route_decorator(dec):
                continue
            methods = _route_methods(dec)
            mutating = bool(methods & _MUTATING_METHODS) or not methods
            if ctx.has_flask and mutating:
                findings.append(
                    _finding(
                        "CC-AUTH-001",
                        "Missing authentication on Flask route handler",
                        "Mutating Flask route lacks `@login_required` or equivalent auth decorator.",
                        Severity.CRITICAL,
                        node,
                        file_path,
                        scanner,
                        "CWE-306",
                        "A01:2021",
                        "Add `@login_required` or JWT auth before handling mutating requests.",
                        reachability_hook=True,
                    )
                )
                break
            if ctx.has_fastapi and mutating and not _fastapi_has_auth_dep(node):
                findings.append(
                    _finding(
                        "CC-AUTH-002",
                        "Missing authentication on FastAPI route handler",
                        "FastAPI route accepts mutating methods without `Depends(get_current_user)` "
                        "or equivalent security dependency.",
                        Severity.CRITICAL,
                        node,
                        file_path,
                        scanner,
                        "CWE-306",
                        "A01:2021",
                        "Inject `current_user: User = Depends(get_current_user)` on protected routes.",
                        reachability_hook=True,
                    )
                )
                break
            if ctx.has_django and mutating and "login_required" not in names:
                findings.append(
                    _finding(
                        "CC-AUTH-008",
                        "Missing authentication on Django view",
                        "Django view handling mutating requests lacks `@login_required`.",
                        Severity.CRITICAL,
                        node,
                        file_path,
                        scanner,
                        "CWE-306",
                        "A01:2021",
                        "Use `@login_required` or DRF permission classes on the view.",
                        reachability_hook=True,
                    )
                )
                break
    for node in ast.walk(root):
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if item.name not in {"post", "put", "patch", "delete"}:
                continue
            names = _decorator_names(item)
            if _has_auth_decorator(names):
                continue
            if ctx.has_django:
                findings.append(
                    _finding(
                        "CC-AUTH-008",
                        "Missing authentication on Django class-based view",
                        f"Django `{node.name}.{item.name}` lacks `@login_required` or permission guard.",
                        Severity.CRITICAL,
                        item,
                        file_path,
                        scanner,
                        "CWE-306",
                        "A01:2021",
                        "Apply `@method_decorator(login_required)` on class-based views.",
                        reachability_hook=True,
                    )
                )
    for node in ast.walk(root):
        if not isinstance(node, ast.FunctionDef):
            continue
        if not ctx.has_django or _has_auth_decorator(_decorator_names(node)):
            continue
        if node.name in {"post", "settings_post", "update", "delete"} or "post" in node.name:
            for inner in ast.walk(node):
                if isinstance(inner, ast.Compare) and any(
                    isinstance(op, ast.Eq) for op in inner.ops
                ):
                    for comp in inner.comparators:
                        if isinstance(comp, ast.Constant) and comp.value == "POST":
                            findings.append(
                                _finding(
                                    "CC-AUTH-008",
                                    "Missing authentication on Django POST handler",
                                    "Function handles POST without `@login_required`.",
                                    Severity.CRITICAL,
                                    node,
                                    file_path,
                                    scanner,
                                    "CWE-306",
                                    "A01:2021",
                                    "Add `@login_required` before processing POST requests.",
                                    reachability_hook=True,
                                )
                            )
                            break
    return findings


def _check_idor_patterns(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id == "get_object_or_404":
            driven_args = list(node.args[1:])
            driven_args.extend(kw.value for kw in node.keywords if kw.value)
            if any(_is_request_driven(arg) for arg in driven_args):
                key = (getattr(node, "lineno", 0), "CC-AUTH-004")
                if key not in seen:
                    seen.add(key)
                    findings.append(
                        _finding(
                            "CC-AUTH-004",
                            "IDOR — get_object_or_404 with user-controlled key",
                            "User-controlled identifier passed to `get_object_or_404` without tenant scope.",
                            Severity.CRITICAL,
                            node,
                            file_path,
                            scanner,
                            "CWE-639",
                            "A01:2021",
                            "Include owner/tenant in lookup kwargs.",
                            reachability_hook=True,
                        )
                    )
            continue
        if not _is_idor_lookup(node):
            continue
        chain = _attr_chain(node.func)
        line = getattr(node, "lineno", 0)
        if chain.endswith(".objects.get") or ".objects.get" in chain:
            rule_id = "CC-AUTH-004"
            title = "IDOR — Django objects.get with user-controlled key"
        elif ".query.get" in chain or "session.query" in chain:
            rule_id = "CC-AUTH-003"
            title = "IDOR — ORM get with user-controlled identifier"
        else:
            rule_id = "CC-AUTH-005"
            title = "IDOR — object lookup without tenant scoping"
        key = (line, rule_id)
        if key in seen:
            continue
        seen.add(key)
        findings.append(
            _finding(
                rule_id,
                title,
                "User-controlled identifier passed to object lookup without visible tenant/owner check.",
                Severity.CRITICAL,
                node,
                file_path,
                scanner,
                "CWE-639",
                "A01:2021",
                "Scope lookups by authenticated user/tenant: "
                "`Model.objects.get(pk=id, owner=request.user)`.",
                reachability_hook=True,
            )
        )
    return findings


def _check_broken_access_control(
    root: ast.AST, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names = _decorator_names(node)
        for dec in node.decorator_list:
            if not _is_route_decorator(dec):
                continue
            path = _route_path(dec)
            if "admin" in path and not _has_admin_decorator(names):
                findings.append(
                    _finding(
                        "CC-AUTH-006",
                        "Broken access control — admin route without role guard",
                        f"Route `{path}` appears administrative but lacks admin/role decorator.",
                        Severity.CRITICAL,
                        node,
                        file_path,
                        scanner,
                        "CWE-862",
                        "A01:2021",
                        "Require admin role: `@roles_required('admin')` or equivalent.",
                        reachability_hook=True,
                    )
                )
            sensitive = any(k in node.name.lower() for k in ("admin", "delete", "export", "privilege"))
            if sensitive and not _has_auth_decorator(names) and ctx.has_flask:
                findings.append(
                    _finding(
                        "CC-AUTH-007",
                        "Broken access control — sensitive handler without auth guard",
                        f"Function `{node.name}` appears privileged but has no auth decorator.",
                        Severity.HIGH,
                        node,
                        file_path,
                        scanner,
                        "CWE-862",
                        "A01:2021",
                        "Add role-based access control before executing privileged operations.",
                        reachability_hook=True,
                    )
                )
    return findings


def _cookie_flag_missing(call: ast.Call, flag: str) -> bool:
    for kw in call.keywords:
        if kw.arg == flag and isinstance(kw.value, ast.Constant) and kw.value.value is False:
            return True
    if flag == "httponly":
        names = {kw.arg for kw in call.keywords if kw.arg}
        if "httponly" not in names:
            return True
    if flag == "secure":
        names = {kw.arg for kw in call.keywords if kw.arg}
        if "secure" not in names:
            return True
    return False


def _check_session_cookie_flags(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        chain = _attr_chain(node.func)
        if not chain.endswith("set_cookie") and chain != "set_cookie":
            continue
        if _cookie_flag_missing(node, "httponly"):
            findings.append(
                _finding(
                    "CC-AUTH-009",
                    "Insecure session cookie — httponly not enforced",
                    "`set_cookie()` missing `httponly=True`. Session tokens are readable from JavaScript.",
                    Severity.MEDIUM,
                    node,
                    file_path,
                    scanner,
                    "CWE-1004",
                    "A07:2021",
                    "Set `httponly=True, secure=True, samesite='Lax'` on session cookies.",
                )
            )
        if _cookie_flag_missing(node, "secure"):
            findings.append(
                _finding(
                    "CC-AUTH-010",
                    "Insecure session cookie — secure flag missing",
                    "`set_cookie()` missing `secure=True` for sensitive session data.",
                    Severity.MEDIUM,
                    node,
                    file_path,
                    scanner,
                    "CWE-614",
                    "A07:2021",
                    "Set `secure=True` in production for all authentication cookies.",
                )
            )
    return findings


def check_auth_access(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """Run CC-AUTH-001…010 authentication and authorization checks."""
    if not root.raw_node:
        return []
    raw = root.raw_node
    findings: list[Finding] = []
    findings.extend(_check_missing_route_auth(raw, file_path, scanner, ctx))
    findings.extend(_check_idor_patterns(raw, file_path, scanner))
    findings.extend(_check_broken_access_control(raw, file_path, scanner, ctx))
    findings.extend(_check_session_cookie_flags(raw, file_path, scanner))
    return findings


def auth_rule_ids() -> set[str]:
    """Rule IDs implemented in this module (for gate verification)."""
    return {f"CC-AUTH-{i:03d}" for i in range(1, 11)}
