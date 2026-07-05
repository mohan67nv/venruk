"""
Logic flaw pattern rules — CC-LOGIC-001…006 (high-confidence only).

Honest pattern matching for TOCTOU, races, and state manipulation.
No claim of full symbolic or business-logic analysis.
"""

from __future__ import annotations

import ast

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode

from ..rule_context import ImportContext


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
    node: ast.AST,
    fp: str,
    sc: str,
    fix: str,
) -> Finding:
    return Finding(
        id=rule_id,
        title=title,
        description=desc,
        severity=Severity.MEDIUM,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.MEDIUM,
        location=_loc(node, fp),
        rule_id=rule_id,
        scanner=sc,
        cwe_id="CWE-362",
        owasp_id="A04:2021",
        fix_suggestion=fix,
        metadata={"logic_hint": True},
    )


def _attr_chain(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_attr_chain(node.value)}.{node.attr}"
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _check_toctou_file_ops(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if not isinstance(test, ast.Call):
            continue
        chain = _attr_chain(test.func)
        if not chain.endswith("path.exists") and not (
            isinstance(test.func, ast.Attribute) and test.func.attr == "exists"
        ):
            continue
        for stmt in node.body:
            for inner in ast.walk(stmt):
                if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
                    if inner.func.id == "open":
                        findings.append(
                            _finding(
                                "CC-LOGIC-001",
                                "Logic flaw — TOCTOU file check then open",
                                "File existence check followed by open is race-prone.",
                                node,
                                file_path,
                                scanner,
                                "Open with O_EXCL or use atomic create (tempfile).",
                            )
                        )
                        break
    for node in ast.walk(root):
        if not isinstance(node, ast.Call):
            continue
        chain = _attr_chain(node.func)
        if chain.endswith("NamedTemporaryFile") or chain.endswith("mkstemp"):
            for kw in node.keywords:
                if kw.arg == "delete" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                    findings.append(
                        _finding(
                            "CC-LOGIC-002",
                            "Logic flaw — predictable temp file race",
                            "Temporary file with delete=False is vulnerable to symlink attacks.",
                            node,
                            file_path,
                            scanner,
                            "Use delete=True or os.open with O_EXCL.",
                        )
                    )
    return findings


def _check_race_patterns(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(root):
        if not isinstance(node, ast.If):
            continue
        if not isinstance(node.test, ast.UnaryOp) or not isinstance(node.test.op, ast.Not):
            continue
        operand = node.test.operand
        if not isinstance(operand, ast.Name):
            continue
        for stmt in node.body:
            for inner in ast.walk(stmt):
                if isinstance(inner, ast.Assign):
                    for target in inner.targets:
                        if isinstance(target, ast.Name) and target.id == operand.id:
                            findings.append(
                                _finding(
                                    "CC-LOGIC-003",
                                    "Logic flaw — check-then-set global flag race",
                                    "Global flag checked and set without synchronization.",
                                    node,
                                    file_path,
                                    scanner,
                                    "Use threading.Lock or atomic initialization.",
                                )
                            )
        if operand.id.endswith("_instance") or operand.id == "instance":
            has_lock = any(
                isinstance(n, ast.With)
                and isinstance(n.items[0].context_expr, ast.Call)
                and _attr_chain(n.items[0].context_expr.func).endswith("Lock")
                for n in ast.walk(node)
            )
            if not has_lock:
                for stmt in node.body:
                    if isinstance(stmt, ast.Assign):
                        findings.append(
                            _finding(
                                "CC-LOGIC-004",
                                "Logic flaw — double-checked locking without lock",
                                "Singleton/lazy init pattern lacks visible lock guard.",
                                node,
                                file_path,
                                scanner,
                                "Use module-level init or threading.Lock around creation.",
                            )
                        )
    return findings


def _check_state_manipulation(root: ast.AST, file_path: str, scanner: str) -> list[Finding]:
    findings: list[Finding] = []
    module_has_lock = any(
        isinstance(n, ast.ImportFrom) and n.module == "threading" and any(
            a.name == "Lock" for a in n.names
        )
        for n in ast.walk(root)
    )
    for node in ast.walk(root):
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
            if isinstance(node.value, ast.Name) and node.value.id in {"state", "cache", "session_store"}:
                if not module_has_lock:
                    findings.append(
                        _finding(
                            "CC-LOGIC-005",
                            "Logic flaw — shared mutable state without lock",
                            "Dict/list state mutated without visible synchronization.",
                            node,
                            file_path,
                            scanner,
                            "Guard shared state with locks or use atomic structures.",
                        )
                    )
        if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add):
            if isinstance(node.target, ast.Name) and node.target.id.endswith("_counter"):
                func = _enclosing_function(root, node)
                if func and not module_has_lock:
                    findings.append(
                        _finding(
                            "CC-LOGIC-006",
                            "Logic flaw — non-atomic counter increment",
                            "Global/request counter incremented without atomic guard.",
                            node,
                            file_path,
                            scanner,
                            "Use itertools, DB sequences, or locked increments.",
                        )
                    )
    return findings


def _enclosing_function(root: ast.AST, target: ast.AST) -> ast.FunctionDef | None:
    best: ast.FunctionDef | None = None
    best_line = -1
    t_line = getattr(target, "lineno", 0)
    for node in ast.walk(root):
        if isinstance(node, ast.FunctionDef):
            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            if start <= t_line <= end and start >= best_line:
                best = node
                best_line = start
    return best


def check_logic_flaws(
    root: AstNode, file_path: str, scanner: str, ctx: ImportContext
) -> list[Finding]:
    """Run CC-LOGIC-001…006 high-confidence logic pattern checks."""
    if not root.raw_node:
        return []
    raw = root.raw_node
    findings: list[Finding] = []
    findings.extend(_check_toctou_file_ops(raw, file_path, scanner))
    findings.extend(_check_race_patterns(raw, file_path, scanner))
    findings.extend(_check_state_manipulation(raw, file_path, scanner))
    return findings


def logic_rule_ids() -> set[str]:
    return {f"CC-LOGIC-{i:03d}" for i in range(1, 7)}
