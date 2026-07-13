"""JavaScript/TypeScript header injection — CC-HDR-JS-001 (NE-1)."""

from __future__ import annotations

import re

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

_SET_HEADER_RE = re.compile(
    r"\.setHeader\s*\(\s*['\"][^'\"]+['\"]\s*,\s*(req\.|request\.|params\.|query\.|body\.|\w+)",
)
_WRITE_HEAD_RE = re.compile(
    r"\.writeHead\s*\(\s*\d+\s*,\s*\{[^}]*(req\.|request\.|params\.|query\.|body\.|\w+)",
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


def check_js_header_injection(root: AstNode, file_path: str, scanner: str) -> list[Finding]:
    """CC-HDR-JS-001 — dynamic Express/Node response headers."""
    findings: list[Finding] = []
    seen_lines: set[int] = set()

    for node in _iter_nodes(root):
        text = _text(node)
        if not text:
            continue
        for pattern, title in (
            (_SET_HEADER_RE, "setHeader with dynamic value"),
            (_WRITE_HEAD_RE, "writeHead headers with dynamic value"),
        ):
            if pattern.search(text):
                line = node.start_line
                if line in seen_lines:
                    continue
                seen_lines.add(line)
                findings.append(
                    Finding(
                        id="CC-HDR-JS-001",
                        title=f"Header injection — {title}",
                        description=(
                            "Response header is set from request-controlled input. "
                            "CRLF injection can smuggle Set-Cookie or Location headers."
                        ),
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=_loc(node, file_path),
                        rule_id="CC-HDR-JS-001",
                        scanner=scanner,
                        cwe_id="CWE-113",
                        owasp_id="A03:2021",
                        fix_suggestion=(
                            "Validate header values; reject \\r and \\n. "
                            "Use framework redirect helpers instead of raw Location headers."
                        ),
                    )
                )
                break

    return findings
