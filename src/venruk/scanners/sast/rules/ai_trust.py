"""
AI & agent trust boundary rules — CC-AI-001…010.

Deterministic SAST for LLM/agent content reaching privileged sinks,
unsafe tool approval, fail-open handlers, and prompt injection patterns.
"""

from __future__ import annotations

import ast

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext

_LLM_NAME_MARKERS = {
    "llm",
    "model",
    "agent",
    "completion",
    "prompt",
    "message",
    "response",
    "output",
    "content",
    "chat",
    "assistant",
    "tool_result",
    "ai_",
}

_PRIVILEGED_SINKS = {
    "system",
    "popen",
    "exec",
    "eval",
    "compile",
    "execute",
    "executemany",
    "raw",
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
        metadata={"ai_trust_surface": True, "reachability_hook": sev == Severity.CRITICAL},
    )


def _name_suggests_llm_content(name: str) -> bool:
    lower = name.lower()
    return any(marker in lower for marker in _LLM_NAME_MARKERS)


def _expr_suggests_llm_content(node: ast.expr) -> bool:
    if isinstance(node, ast.Name):
        return _name_suggests_llm_content(node.id)
    if isinstance(node, ast.Attribute):
        if node.attr in {"content", "text", "message", "output", "completion"}:
            return True
        return _name_suggests_llm_content(_attr_chain(node))
    if isinstance(node, ast.Subscript):
        return _expr_suggests_llm_content(node.value)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr in {"invoke", "generate", "complete", "chat", "run"}:
            return True
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and _name_suggests_llm_content(child.id):
            return True
    return False


def _attr_chain(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_attr_chain(node.value)}.{node.attr}"
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _is_subprocess_sink(call: ast.Call) -> bool:
    chain = _attr_chain(call.func)
    if chain.endswith("subprocess.run") or chain.endswith("subprocess.call"):
        return True
    if chain.endswith("subprocess.Popen") or chain == "Popen":
        return True
    if isinstance(call.func, ast.Attribute) and call.func.attr == "system":
        return True
    if isinstance(call.func, ast.Name) and call.func.id == "system":
        return True
    return False


def _check_llm_to_privileged_sinks(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        driven = any(_expr_suggests_llm_content(arg) for arg in node.args)
        driven = driven or any(
            kw.value and _expr_suggests_llm_content(kw.value) for kw in node.keywords
        )
        if not driven:
            continue
        if _is_subprocess_sink(node):
            findings.append(
                _finding(
                    "CC-AI-001",
                    "Agent output passed to subprocess",
                    "LLM or agent-generated content reaches a command execution sink.",
                    Severity.CRITICAL,
                    node,
                    file_path,
                    scanner,
                    "CWE-78",
                    "A03:2021",
                    "Validate and sandbox agent output before shell invocation.",
                )
            )
        func = node.func
        if isinstance(func, ast.Name) and func.id in {"eval", "exec"}:
            findings.append(
                _finding(
                    "CC-AI-002",
                    "Agent output passed to eval/exec",
                    "Untrusted model content executed dynamically.",
                    Severity.CRITICAL,
                    node,
                    file_path,
                    scanner,
                    "CWE-94",
                    "A03:2021",
                    "Never eval LLM output; use structured tool schemas.",
                )
            )
        chain = _attr_chain(func)
        if chain.endswith(".execute") or chain.endswith(".executemany") or (
            isinstance(func, ast.Attribute) and func.attr in {"execute", "executemany", "raw"}
        ):
            findings.append(
                _finding(
                    "CC-AI-003",
                    "Agent output passed to SQL execution",
                    "Model-generated text used in SQL without parameterization.",
                    Severity.CRITICAL,
                    node,
                    file_path,
                    scanner,
                    "CWE-89",
                    "A03:2021",
                    "Use parameterized queries; never pass LLM text to raw SQL.",
                )
            )
    return findings


def _check_tool_approval(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg in {"auto_approve", "autoApprove", "skip_approval"} and isinstance(
                    kw.value, ast.Constant
                ):
                    if kw.value.value is True:
                        findings.append(
                            _finding(
                                "CC-AI-004",
                                "Tool auto-approval enabled",
                                f"`{kw.arg}=True` bypasses human or policy approval for agent tools.",
                                Severity.HIGH,
                                node,
                                file_path,
                                scanner,
                                "CWE-284",
                                "A04:2021",
                                "Require explicit approval before executing privileged tools.",
                            )
                        )
            chain = _attr_chain(node.func)
            if "Tool" in chain or "MCPServer" in chain or chain.endswith("register_tool"):
                has_gate = any(
                    kw.arg in {"require_approval", "human_in_the_loop", "approval_required"}
                    for kw in node.keywords
                )
                if not has_gate:
                    findings.append(
                        _finding(
                            "CC-AI-005",
                            "MCP/tool registration without approval gate",
                            "Agent tool registered without `require_approval` or equivalent guard.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-284",
                            "A04:2021",
                            "Register tools with mandatory approval workflow.",
                        )
                    )
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and "tool" in target.id.lower():
                    if isinstance(node.value, ast.Dict):
                        for key, val in zip(node.value.keys, node.value.values):
                            if isinstance(key, ast.Constant) and key.value == "auto_approve":
                                if isinstance(val, ast.Constant) and val.value is True:
                                    findings.append(
                                        _finding(
                                            "CC-AI-004",
                                            "Tool config enables auto-approval",
                                            "Tool dictionary sets `auto_approve=True`.",
                                            Severity.HIGH,
                                            node,
                                            file_path,
                                            scanner,
                                            "CWE-284",
                                            "A04:2021",
                                            "Disable auto-approval for privileged agent tools.",
                                        )
                                    )
    return findings


def _is_fail_open_handler(func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    name = func.name.lower()
    return any(token in name for token in ("tool", "agent", "mcp", "invoke", "execute"))


def _check_fail_open_handlers(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not _is_fail_open_handler(node):
            continue
        for stmt in ast.walk(node):
            if not isinstance(stmt, ast.Try):
                continue
            for handler in stmt.handlers:
                if handler.type is None or (
                    isinstance(handler.type, ast.Name) and handler.type.id == "Exception"
                ):
                    for body_stmt in handler.body:
                        if isinstance(body_stmt, ast.Pass):
                            findings.append(
                                _finding(
                                    "CC-AI-006",
                                    "Fail-open exception around agent tool handler",
                                    "Bare `except: pass` swallows tool execution errors.",
                                    Severity.HIGH,
                                    handler,
                                    file_path,
                                    scanner,
                                    "CWE-755",
                                    "A04:2021",
                                    "Fail closed on tool errors; log and block execution.",
                                )
                            )
                        if isinstance(body_stmt, ast.Return) and body_stmt.value is None:
                            findings.append(
                                _finding(
                                    "CC-AI-006",
                                    "Fail-open return in agent tool handler",
                                    "Tool handler returns silently after exception.",
                                    Severity.HIGH,
                                    handler,
                                    file_path,
                                    scanner,
                                    "CWE-755",
                                    "A04:2021",
                                    "Re-raise or return explicit denial on tool failure.",
                                )
                            )
    return findings


def _check_ungrounded_render(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        chain = _attr_chain(node.func)
        if chain.endswith("mark_safe") or chain.endswith("Markdown") or chain.endswith("render"):
            for arg in node.args:
                if _expr_suggests_llm_content(arg):
                    has_badge = any(
                        isinstance(kw.value, ast.Name) and "badge" in kw.value.id.lower()
                        for kw in node.keywords
                        if kw.value
                    )
                    if not has_badge:
                        findings.append(
                            _finding(
                                "CC-AI-007",
                                "LLM output rendered without grounding contract",
                                "Model output rendered without EvidenceBadge or sanitization guard.",
                                Severity.HIGH,
                                node,
                                file_path,
                                scanner,
                                "CWE-79",
                                "A03:2021",
                                "Render LLM output through EvidenceBadge + HTML sanitization.",
                            )
                        )
    return findings


def _check_prompt_injection_patterns(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if isinstance(node, ast.JoinedStr):
            parts_user = False
            parts_system = False
            for val in node.values:
                if isinstance(val, ast.Constant) and isinstance(val.value, str):
                    if "system" in val.value.lower() or "instruction" in val.value.lower():
                        parts_system = True
                if isinstance(val, ast.FormattedValue) and _expr_suggests_llm_content(val.value):
                    parts_user = True
            if parts_system and parts_user:
                findings.append(
                    _finding(
                        "CC-AI-008",
                        "User content interpolated into system prompt",
                        "f-string builds system prompt from untrusted user/model input.",
                        Severity.HIGH,
                        node,
                        file_path,
                        scanner,
                        "CWE-74",
                        "A03:2021",
                        "Keep system prompts static; pass user content in separate message role.",
                    )
                )
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                if "system" in node.left.value.lower() and _expr_suggests_llm_content(node.right):
                    findings.append(
                        _finding(
                            "CC-AI-009",
                            "User content concatenated into system prompt",
                            "String concatenation merges untrusted input into system instructions.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-74",
                            "A03:2021",
                            "Use role-separated message arrays instead of string concat.",
                        )
                    )
        if isinstance(node, ast.Call):
            chain = _attr_chain(node.func)
            if chain.endswith("Template.render") or chain.endswith("render_template_string") or (
                isinstance(node.func, ast.Attribute) and node.func.attr == "render"
            ):
                driven = any(_expr_suggests_llm_content(arg) for arg in node.args)
                driven = driven or any(
                    kw.value and _expr_suggests_llm_content(kw.value) for kw in node.keywords
                )
                if driven:
                    findings.append(
                        _finding(
                            "CC-AI-010",
                            "LLM output rendered in template engine",
                            "Model output passed to template render without sandbox.",
                            Severity.HIGH,
                            node,
                            file_path,
                            scanner,
                            "CWE-94",
                            "A03:2021",
                            "Use plain text display or strict template sandbox for LLM output.",
                        )
                    )
    return findings


def check_ai_trust(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """Run CC-AI-001…010 AI trust boundary checks."""
    if not root.raw_node:
        return []
    raw = root.raw_node
    findings: list[Finding] = []
    findings.extend(_check_llm_to_privileged_sinks(raw, file_path, scanner))
    findings.extend(_check_tool_approval(raw, file_path, scanner))
    findings.extend(_check_fail_open_handlers(raw, file_path, scanner))
    findings.extend(_check_ungrounded_render(raw, file_path, scanner))
    findings.extend(_check_prompt_injection_patterns(raw, file_path, scanner))
    return findings


def ai_rule_ids() -> set[str]:
    return {f"CC-AI-{i:03d}" for i in range(1, 11)}
