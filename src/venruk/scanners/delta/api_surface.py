"""
PR delta auth gate — CC-DELTA-001…004.

Compares API route surface in changed files and flags new endpoints
without auth, rate limits, or safe assignment patterns.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
_AUTH_DECORATORS = {
    "login_required",
    "requires_auth",
    "jwt_required",
    "permission_required",
    "roles_required",
    "authenticated",
}
_RATE_LIMIT = {"limit", "rate_limit", "ratelimit", "throttle", "throttled"}


@dataclass(frozen=True)
class DeltaAuthViolation:
    rule_id: str
    file_path: str
    line: int
    message: str
    function: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "file_path": self.file_path,
            "line": self.line,
            "message": self.message,
            "function": self.function,
        }


def delta_rule_ids() -> set[str]:
    return {f"CC-DELTA-{i:03d}" for i in range(1, 5)}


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


def _route_info(dec: ast.expr) -> tuple[str, set[str]]:
    path = ""
    methods: set[str] = set()
    if isinstance(dec, ast.Call):
        if dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str):
            path = dec.args[0].value
        for kw in dec.keywords:
            if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for elt in kw.value.elts:
                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                        methods.add(elt.value.upper())
        if isinstance(dec.func, ast.Attribute):
            attr = dec.func.attr.lower()
            if attr in {"post", "put", "patch", "delete"}:
                methods.add(attr.upper())
    return path, methods


def _extract_handlers(source: str) -> dict[str, dict[str, Any]]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    handlers: dict[str, dict[str, Any]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names = _decorator_names(node)
        routes: list[dict[str, Any]] = []
        for dec in node.decorator_list:
            if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                continue
            if dec.func.attr not in {"route", "get", "post", "put", "patch", "delete", "api_route"}:
                continue
            path, methods = _route_info(dec)
            routes.append({"path": path, "methods": methods})
        if routes:
            handlers[node.name] = {
                "line": getattr(node, "lineno", 1),
                "decorators": names,
                "routes": routes,
            }
    return handlers


def _added_handler_names(before: str, after: str) -> set[str]:
    before_handlers = set(_extract_handlers(before))
    after_handlers = set(_extract_handlers(after))
    return after_handlers - before_handlers


def compare_api_surface(
    before: str,
    after: str,
    file_path: str,
) -> list[DeltaAuthViolation]:
    """Return CC-DELTA violations for handlers newly introduced in `after`."""
    violations: list[DeltaAuthViolation] = []
    before_map = _extract_handlers(before)
    after_map = _extract_handlers(after)
    new_names = set(after_map) - set(before_map)

    for name in sorted(new_names):
        info = after_map[name]
        line = info["line"]
        names = info["decorators"]
        routes = info["routes"]
        mutating = any(r["methods"] & _MUTATING or not r["methods"] for r in routes)
        if mutating and not (names & _AUTH_DECORATORS):
            path = routes[0]["path"] if routes else name
            violations.append(
                DeltaAuthViolation(
                    "CC-DELTA-001",
                    file_path,
                    line,
                    f"New mutating route `{path}` lacks auth decorator",
                    name,
                )
            )
        if mutating and not (names & _RATE_LIMIT) and not any("rate" in n.lower() for n in names):
            violations.append(
                DeltaAuthViolation(
                    "CC-DELTA-002",
                    file_path,
                    line,
                    f"New mutating route `{name}` lacks rate limit decorator",
                    name,
                )
            )

    if re.search(r"\*\*request\.(json|form|data)\b", after) and not re.search(
        r"\*\*request\.(json|form|data)\b", before
    ):
        violations.append(
            DeltaAuthViolation(
                "CC-DELTA-003",
                file_path,
                1,
                "New mass-assignment pattern from request payload detected",
            )
        )

    new_paths = {
        r["path"]
        for name in new_names
        for r in after_map[name]["routes"]
        if r["path"]
    }
    if new_paths and "middleware" not in after.lower() and "login_required" not in after:
        for path in sorted(new_paths):
            if path.startswith("/api") or "admin" in path:
                violations.append(
                    DeltaAuthViolation(
                        "CC-DELTA-004",
                        file_path,
                        after_map[next(iter(new_names))]["line"],
                        f"New API path `{path}` without visible auth middleware registration",
                    )
                )
                break

    return violations


def _read_at_ref(root: Path, ref: str, rel_path: str) -> str:
    try:
        import git

        repo = git.Repo(root, search_parent_directories=True)
        return repo.git.show(f"{ref}:{rel_path}")
    except Exception:
        return ""


def scan_delta_auth(
    root_path: Path,
    changed_files: list[str],
    *,
    base_ref: str = "HEAD",
) -> list[DeltaAuthViolation]:
    """Scan changed Python files for new unauthenticated API surface."""
    violations: list[DeltaAuthViolation] = []
    root = root_path.resolve()
    for rel in changed_files:
        if not rel.endswith(".py"):
            continue
        full = root / rel
        if not full.is_file():
            continue
        before = _read_at_ref(root, base_ref, rel)
        after = full.read_text(encoding="utf-8")
        violations.extend(compare_api_surface(before, after, rel))
    return violations
