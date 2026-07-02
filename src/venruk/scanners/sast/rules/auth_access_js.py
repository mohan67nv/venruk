"""JavaScript/TypeScript auth patterns — CC-AUTH-JS-001…004 (NE-2)."""

from __future__ import annotations

import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

_OPEN_ROUTE_RE = re.compile(
    r"\b(app|router)\.(post|put|patch|delete)\(\s*['\"][^'\"]+['\"]\s*,\s*(?!.*auth)",
    re.IGNORECASE,
)
_JWT_DECODE_NO_VERIFY_RE = re.compile(
    r"jwt\.(verify|decode)\([^)]*verify\s*:\s*false",
    re.IGNORECASE,
)
_ADMIN_ROUTE_OPEN_RE = re.compile(
    r"\b(app|router)\.(get|post)\(\s*['\"]/admin",
    re.IGNORECASE,
)
_USER_ID_PARAM_RE = re.compile(
    r"\.find(?:One|ById)?\(\s*(req\.|request\.|params\.|query\.)",
)


def _loc(node: AstNode, file_path: str) -> Location:
    return Location(
        file_path=file_path,
        start_line=node.start_line,
        end_line=node.end_line,
        start_col=node.start_col,
        end_col=node.end_col,
    )


def _text(node: AstNode) -> str:
    raw = node.raw_node
    if raw is None:
        return ""
    text = raw.text
    if isinstance(text, bytes):
        return text.decode("utf-8", errors="replace")
    return str(text) if text is not None else ""


def _iter_nodes(root: AstNode):
    stack = [root]
    while stack:
        current = stack.pop()
        yield current
        raw = current.raw_node
        if raw is not None:
            for child in reversed(raw.children):
                stack.append(
                    AstNode(
                        type=child.type,
                        name=None,
                        start_line=child.start_point[0] + 1,
                        end_line=child.end_point[0] + 1,
                        start_col=child.start_point[1],
                        end_col=child.end_point[1],
                        raw_node=child,
                    )
                )


def check_js_auth_access(root: AstNode, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()

    def emit(rule_id: str, title: str, desc: str, node: AstNode, fix: str) -> None:
        key = (node.start_line, rule_id)
        if key in seen:
            return
        seen.add(key)
        findings.append(
            Finding(
                id=rule_id,
                title=title,
                description=desc,
                severity=Severity.CRITICAL if "IDOR" in title or "Missing" in title else Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.MEDIUM,
                location=_loc(node, file_path),
                rule_id=rule_id,
                scanner=scanner,
                cwe_id="CWE-306",
                owasp_id="A01:2021",
                fix_suggestion=fix,
                metadata={"reachability_hook": True, "auth_surface": True},
            )
        )

    for node in _iter_nodes(root):
        text = _text(node)
        if not text:
            continue
        if _OPEN_ROUTE_RE.search(text):
            emit(
                "CC-AUTH-JS-001",
                "Missing authentication on Express mutating route",
                "Mutating Express route registered without visible auth middleware.",
                node,
                "Apply auth middleware before route handlers: `router.post('/x', auth, handler)`.",
            )
        if _JWT_DECODE_NO_VERIFY_RE.search(text):
            emit(
                "CC-AUTH-JS-002",
                "JWT verified with verify disabled",
                "JWT decode/verify called with verification disabled.",
                node,
                "Always verify JWT signatures with a trusted secret or JWKS.",
            )
        if _ADMIN_ROUTE_OPEN_RE.search(text) and not re.search(
            r"\b(auth|requireAdmin|requireRole|isAdmin)\b", text, re.IGNORECASE
        ):
            emit(
                "CC-AUTH-JS-003",
                "Admin route without role guard",
                "Administrative route may be exposed without role middleware.",
                node,
                "Protect `/admin` routes with role-based middleware.",
            )
        if _USER_ID_PARAM_RE.search(text):
            emit(
                "CC-AUTH-JS-004",
                "IDOR — database lookup with request-controlled id",
                "Document lookup uses request-controlled identifier without scoping.",
                node,
                "Scope queries by authenticated tenant/user id.",
            )

    return findings
