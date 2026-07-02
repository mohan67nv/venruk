"""
API security rules — CC-API-001…008.

Mass assignment, missing rate limits, excessive serialization, and
unauthenticated API handlers.
"""

from __future__ import annotations

import ast

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext

_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

_REQUEST_ROOTS = {"request", "req", "self.request"}

_RATE_LIMIT_DECORATORS = {
    "limit",
    "rate_limit",
    "ratelimit",
    "throttle",
    "throttled",
    "ratelimited",
}

_AUTH_DECORATORS = {
    "login_required",
    "requires_auth",
    "jwt_required",
    "permission_required",
    "roles_required",
    "authenticated",
}

_SENSITIVE_PATH = ("admin", "delete", "password", "login", "export", "privilege", "token")

_SENSITIVE_RESPONSE_KEYS = {
    "password",
    "password_hash",
    "hashed_password",
    "secret",
    "secret_key",
    "api_key",
    "ssn",
    "social_security",
    "private_key",
    "access_token",
    "refresh_token",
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
    *,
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
        metadata={"api_surface": True},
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


def _has_rate_limit(names: set[str]) -> bool:
    return bool(names & _RATE_LIMIT_DECORATORS) or any(
        n.startswith("limit") or "rate" in n.lower() for n in names
    )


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
            }:
                return True
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute):
            if isinstance(n.value.value, ast.Name) and n.value.value.id in _REQUEST_ROOTS:
                return True
        if isinstance(n, ast.Starred) and _is_request_driven(n.value):
            return True
    return False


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


def _route_path(dec: ast.expr) -> str:
    if isinstance(dec, ast.Call) and dec.args:
        first = dec.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value.lower()
    return ""


def _is_route_decorator(dec: ast.expr) -> bool:
    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
        return dec.func.attr in {"route", "get", "post", "put", "patch", "delete", "api_route"}
    return False


def _check_mass_assignment(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id in {"dict", "update"}:
            continue
        for arg in node.args:
            if isinstance(arg, ast.Dict) and _is_request_driven(arg):
                findings.append(
                    _finding(
                        "CC-API-001",
                        "Mass assignment — request payload unpacked into constructor",
                        "User-controlled mapping passed directly into object construction.",
                        Severity.HIGH,
                        node,
                        file_path,
                        scanner,
                        "CWE-915",
                        "A04:2021",
                        "Allow-list fields before binding request data to models.",
                    )
                )
                break
        for kw in node.keywords:
            if kw.arg is None and kw.value and _is_request_driven(kw.value):
                findings.append(
                    _finding(
                        "CC-API-001",
                        "Mass assignment — request payload unpacked into constructor",
                        "User-controlled mapping passed directly into object construction.",
                        Severity.HIGH,
                        node,
                        file_path,
                        scanner,
                        "CWE-915",
                        "A04:2021",
                        "Allow-list fields before binding request data to models.",
                    )
                )
                break
            if kw.arg and _is_request_driven(kw.value):
                findings.append(
                    _finding(
                        "CC-API-001",
                        "Mass assignment — request field bound in call",
                        f"Request-derived value passed to `{kw.arg}` without validation.",
                        Severity.HIGH,
                        node,
                        file_path,
                        scanner,
                        "CWE-915",
                        "A04:2021",
                        "Validate and allow-list assignable fields.",
                    )
                )
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"update", "create", "merge"}:
            for arg in node.args:
                if _is_request_driven(arg) or (
                    isinstance(arg, ast.Dict) and any(_is_request_driven(v) for v in arg.values)
                ):
                    findings.append(
                        _finding(
                            "CC-API-002",
                            "Mass assignment — ORM update from request mapping",
                            "Request payload merged into persistence layer without field allow-list.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-915",
                            "A04:2021",
                            "Use explicit DTO/schema with allowed fields only.",
                        )
                    )
                    break
            for kw in node.keywords:
                if kw.arg is None and kw.value and _is_request_driven(kw.value):
                    findings.append(
                        _finding(
                            "CC-API-002",
                            "Mass assignment — ORM update from request mapping",
                            "Request payload merged into persistence layer without field allow-list.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-915",
                            "A04:2021",
                            "Use explicit DTO/schema with allowed fields only.",
                        )
                    )
                    break
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"model_validate", "parse_obj"}:
            for arg in node.args:
                if _is_request_driven(arg):
                    findings.append(
                        _finding(
                            "CC-API-002",
                            "Mass assignment — Pydantic model_validate from request",
                            "Untrusted request mapping validated into model without field restrictions.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-915",
                            "A04:2021",
                            "Use dedicated input schemas with explicit fields.",
                        )
                    )
                    break
    return findings


def _check_rate_limits(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names = _decorator_names(node)
        if _has_rate_limit(names):
            continue
        for dec in node.decorator_list:
            if not _is_route_decorator(dec):
                continue
            path = _route_path(dec)
            methods = _route_methods(dec)
            mutating = bool(methods & _MUTATING_METHODS) or not methods
            if any(k in path for k in _SENSITIVE_PATH):
                findings.append(
                    _finding(
                        "CC-API-003",
                        "Missing rate limit on sensitive API endpoint",
                        f"Route `{path or node.name}` lacks rate limiting decorator.",
                        Severity.MEDIUM,
                        node,
                        file_path,
                        scanner,
                        "CWE-770",
                        "A04:2021",
                        "Apply `@limiter.limit(...)` on login/admin/export endpoints.",
                    )
                )
                break
            if mutating:
                findings.append(
                    _finding(
                        "CC-API-004",
                        "Missing rate limit on mutating API endpoint",
                        "Mutating route accepts writes without throttling decorator.",
                        Severity.MEDIUM,
                        node,
                        file_path,
                        scanner,
                        "CWE-770",
                        "A04:2021",
                        "Add rate limits to POST/PUT/PATCH/DELETE handlers.",
                    )
                )
                break
    return findings


def _check_serialization(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    route_handlers: set[str] = set()
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in node.decorator_list:
            if _is_route_decorator(dec) or (
                isinstance(dec, ast.Call)
                and isinstance(dec.func, ast.Name)
                and dec.func.id == "api_view"
            ):
                route_handlers.add(node.name)
                break
    for node in ast.walk(root):
        if isinstance(node, ast.Call):
            chain = _attr_chain(node.func)
            if chain.endswith("jsonify") or chain.endswith("to_dict"):
                for arg in node.args:
                    if isinstance(arg, ast.Name) and not arg.id.startswith("_"):
                        findings.append(
                            _finding(
                                "CC-API-005",
                                "Excessive serialization — ORM object returned directly",
                                "Database model serialized without field allow-list.",
                                Severity.MEDIUM,
                                node,
                                file_path,
                                scanner,
                                "CWE-200",
                                "A04:2021",
                                "Return response DTOs with explicit public fields.",
                            )
                        )
                        break
        if isinstance(node, ast.Return) and node.value:
            if isinstance(node.value, ast.Name):
                func = _enclosing_function(root, node)
                if func and func.name in route_handlers:
                    findings.append(
                        _finding(
                            "CC-API-005",
                            "Excessive serialization — raw model returned",
                            "Handler returns model instance without response schema.",
                            Severity.MEDIUM,
                            node,
                            file_path,
                            scanner,
                            "CWE-200",
                            "A04:2021",
                            "Serialize through a response schema.",
                        )
                    )
            if isinstance(node.value, ast.Dict):
                for key in node.value.keys:
                    if isinstance(key, ast.Constant) and isinstance(key.value, str):
                        if key.value.lower() in _SENSITIVE_RESPONSE_KEYS:
                            findings.append(
                                _finding(
                                    "CC-API-006",
                                    "Sensitive field exposed in API response dict",
                                    f"Response includes `{key.value}` which may leak secrets.",
                                    Severity.HIGH,
                                    node,
                                    file_path,
                                    scanner,
                                    "CWE-200",
                                    "A04:2021",
                                    "Remove sensitive fields from public API responses.",
                                )
                            )
    for node in ast.walk(root):
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not isinstance(item, ast.ClassDef):
                continue
            for stmt in item.body:
                if isinstance(stmt, ast.Assign):
                    for target in stmt.targets:
                        if isinstance(target, ast.Name) and target.id == "fields":
                            if isinstance(stmt.value, ast.Constant) and stmt.value.value == "__all__":
                                findings.append(
                                    _finding(
                                        "CC-API-008",
                                        "Excessive serialization — DRF fields = '__all__'",
                                        "Serializer exposes all model fields including sensitive columns.",
                                        Severity.HIGH,
                                        item,
                                        file_path,
                                        scanner,
                                        "CWE-200",
                                        "A04:2021",
                                        "Declare explicit serializer fields.",
                                    )
                                )
    return findings


def _attr_chain(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_attr_chain(node.value)}.{node.attr}"
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _enclosing_function(root: ast.AST, target: ast.AST) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    best: ast.FunctionDef | ast.AsyncFunctionDef | None = None
    best_line = -1
    t_line = getattr(target, "lineno", 0)
    for node in ast.walk(root):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            if start <= t_line <= end and start >= best_line:
                best = node
                best_line = start
    return best


def _check_api_auth(root: ast.AST, file_path: str, scanner: str, ctx: ImportContext) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names = _decorator_names(node)
        if names & _AUTH_DECORATORS:
            continue
        for dec in node.decorator_list:
            if not isinstance(dec, ast.Call):
                continue
            if isinstance(dec.func, ast.Name) and dec.func.id == "api_view":
                mutating = False
                methods_kw = next((kw for kw in dec.keywords if kw.arg == "methods"), None)
                method_lists = []
                if methods_kw and isinstance(methods_kw.value, (ast.List, ast.Tuple)):
                    method_lists.append(methods_kw.value)
                if dec.args and isinstance(dec.args[0], (ast.List, ast.Tuple)):
                    method_lists.append(dec.args[0])
                for method_list in method_lists:
                    for elt in method_list.elts:
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                            if elt.value.upper() in _MUTATING_METHODS:
                                mutating = True
                if mutating or node.name in {"post", "create", "update", "destroy"}:
                    has_perm = any(
                        isinstance(kw, ast.keyword)
                        and kw.arg in {"permission_classes", "authentication_classes"}
                        for kw in dec.keywords
                    )
                    if not has_perm and "permission_classes" not in names:
                        findings.append(
                            _finding(
                                "CC-API-007",
                                "Unauthenticated DRF API view",
                                "`@api_view` mutating handler lacks permission_classes guard.",
                                Severity.CRITICAL,
                                node,
                                file_path,
                                scanner,
                                "CWE-306",
                                "A01:2021",
                                "Add `permission_classes=[IsAuthenticated]` to API views.",
                            )
                        )
    return findings


def check_api_security(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """Run CC-API-001…008 API security checks."""
    if not root.raw_node:
        return []
    raw = root.raw_node
    findings: list[Finding] = []
    findings.extend(_check_mass_assignment(raw, file_path, scanner))
    findings.extend(_check_rate_limits(raw, file_path, scanner))
    findings.extend(_check_serialization(raw, file_path, scanner))
    findings.extend(_check_api_auth(raw, file_path, scanner, ctx))
    return findings


def api_rule_ids() -> set[str]:
    return {f"CC-API-{i:03d}" for i in range(1, 9)}
