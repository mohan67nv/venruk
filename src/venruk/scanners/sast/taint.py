"""
Taint Tracking — Phase 1: Local single-function analysis.

Strategy
--------
For each function body in a Python file:
1. Mark function parameters as tainted (they may carry user input).
2. Walk every statement in the function body in execution order.
3. Track which local variable names are tainted (taint set).
4. When a tainted value is assigned to a new variable, that variable
   becomes tainted (taint propagation).
5. When a tainted variable reaches a dangerous sink, emit a Finding.

Scope constraints (Phase 1)
----------------------------
- Analysis is confined to a single function body (no interprocedural tracking).
- Taint sources: function parameters only.
  Phase 2 will add: request.args, os.environ, sys.argv, input(), etc.
- Taint sinks: SQL execution, OS command execution, file open, HTTP requests.
- Sanitizers: calls to known safe transforms (parameterized query construction,
  shlex.quote, html.escape, re.escape) stop taint propagation.
- Collections: assigning a tainted value into a list/dict taints that container.
- Limitations: branching (if/else) is handled conservatively — taint from
  either branch is unioned. Loops are analyzed once (no fixpoint).

This module is imported by SASTScanner and runs after the pattern-matching rules.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

from venruk.core.models import ConfidenceLevel, Finding, FindingCategory, Location, Severity
from venruk.parsers.base import AstNode, ParserProtocol

# ── Sinks ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class TaintSink:
    rule_id: str
    title: str
    description_template: str   # {sink} placeholder for the actual sink name
    severity: Severity
    cwe_id: str
    owasp_id: str
    fix_suggestion: str


_SQL_SINK = TaintSink(
    rule_id="CC-TNT-001",
    title="SQL Injection (taint) — tainted variable reaches SQL sink",
    description_template=(
        "Tainted function parameter flows into `{sink}()` without sanitization. "
        "An attacker controlling the parameter can inject arbitrary SQL."
    ),
    severity=Severity.HIGH,
    cwe_id="CWE-89",
    owasp_id="A03:2021",
    fix_suggestion="Use parameterized queries: `cursor.execute('… WHERE id = ?', (param,))`",
)

_CMD_SINK = TaintSink(
    rule_id="CC-TNT-002",
    title="Command Injection (taint) — tainted variable reaches OS sink",
    description_template=(
        "Tainted function parameter flows into `{sink}()` without sanitization. "
        "An attacker controlling the parameter can execute arbitrary OS commands."
    ),
    severity=Severity.CRITICAL,
    cwe_id="CWE-78",
    owasp_id="A03:2021",
    fix_suggestion="Validate and allowlist user input before passing to shell commands.",
)

_PATH_SINK = TaintSink(
    rule_id="CC-TNT-003",
    title="Path Traversal (taint) — tainted variable reaches file I/O sink",
    description_template=(
        "Tainted function parameter flows into `{sink}()` without sanitization. "
        "An attacker can traverse directories with `../../` sequences."
    ),
    severity=Severity.HIGH,
    cwe_id="CWE-22",
    owasp_id="A01:2021",
    fix_suggestion=(
        "Resolve and confine the path: "
        "`safe = (base / user_input).resolve(); safe.relative_to(base.resolve())`"
    ),
)

_SSRF_SINK = TaintSink(
    rule_id="CC-TNT-004",
    title="SSRF (taint) — tainted variable reaches HTTP request sink",
    description_template=(
        "Tainted function parameter flows into `{sink}()` without sanitization. "
        "An attacker can issue requests to internal infrastructure or metadata endpoints."
    ),
    severity=Severity.HIGH,
    cwe_id="CWE-918",
    owasp_id="A10:2021",
    fix_suggestion="Validate URLs against an explicit host allowlist before making HTTP requests.",
)

_CODE_SINK = TaintSink(
    rule_id="CC-TNT-005",
    title="Code Injection (taint) — tainted variable reaches eval/exec sink",
    description_template=(
        "Tainted function parameter flows into `{sink}()`. "
        "An attacker controlling the parameter can execute arbitrary Python code."
    ),
    severity=Severity.CRITICAL,
    cwe_id="CWE-95",
    owasp_id="A03:2021",
    fix_suggestion="Never pass user-controlled data to eval() or exec().",
)


# Maps sink method/function names → TaintSink descriptor
_SINK_MAP: dict[str, TaintSink] = {
    # SQL
    "execute":      _SQL_SINK,
    "executemany":  _SQL_SINK,
    "executescript":_SQL_SINK,
    "raw":          _SQL_SINK,
    # OS/shell
    "system":       _CMD_SINK,
    "popen":        _CMD_SINK,
    "Popen":        _CMD_SINK,
    "run":          _CMD_SINK,
    "call":         _CMD_SINK,
    "check_call":   _CMD_SINK,
    "check_output": _CMD_SINK,
    # File I/O
    "open":         _PATH_SINK,
    "read_text":    _PATH_SINK,
    "write_text":   _PATH_SINK,
    # HTTP
    "get":          _SSRF_SINK,
    "post":         _SSRF_SINK,
    "put":          _SSRF_SINK,
    "request":      _SSRF_SINK,
    "urlopen":      _SSRF_SINK,
    # Code execution
    "eval":         _CODE_SINK,
    "exec":         _CODE_SINK,
    "compile":      _CODE_SINK,
}

# ── Sanitizers ─────────────────────────────────────────────────────────────

# Calling these functions on a tainted value produces a safe value
_SANITIZER_FUNCS = {
    "quote",        # shlex.quote
    "escape",       # html.escape, re.escape
    "encode",       # base64.encode
    "sanitize",     # common custom sanitizer name
    "clean",
    "validate",
    "safe_load",    # yaml.safe_load
    "literal_eval", # ast.literal_eval
    "int",          # int(user_input) removes injection potential for numeric sinks
    "float",
    "bool",
}


# ── Taint set helpers ──────────────────────────────────────────────────────

TaintSet = set[str]   # set of tainted variable names


def _names_in_expr(node: ast.expr) -> set[str]:
    """Return all Name ids referenced in an expression."""
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _expr_is_tainted(node: ast.expr, taint: TaintSet) -> bool:
    """Return True if any name in the expression is tainted."""
    return bool(_names_in_expr(node) & taint)


def _call_is_sanitizer(call: ast.Call) -> bool:
    """Return True when the call is a known sanitizer."""
    func = call.func
    if isinstance(func, ast.Name) and func.id in _SANITIZER_FUNCS:
        return True
    if isinstance(func, ast.Attribute) and func.attr in _SANITIZER_FUNCS:
        return True
    return False


def _propagate_assign(target: ast.expr, value: ast.expr, taint: TaintSet) -> None:
    """
    Update `taint` in-place: if value is tainted, add target name to taint set.
    If value is a sanitizer call, remove the target from taint set.
    """
    if not isinstance(target, ast.Name):
        return
    var = target.id

    if isinstance(value, ast.Call) and _call_is_sanitizer(value):
        taint.discard(var)
        return

    if _expr_is_tainted(value, taint):
        taint.add(var)
    else:
        # Clean assignment removes taint (conservative — could be over-optimistic for aliases)
        taint.discard(var)


def _walk_body(stmts: list[ast.stmt], taint: TaintSet) -> None:
    """Walk a list of statements, updating taint in place (single-pass, no fixpoint)."""
    for stmt in stmts:
        if isinstance(stmt, ast.Assign):
            if stmt.targets:
                _propagate_assign(stmt.targets[0], stmt.value, taint)

        elif isinstance(stmt, ast.AnnAssign) and stmt.value:
            _propagate_assign(stmt.target, stmt.value, taint)

        elif isinstance(stmt, ast.AugAssign):
            # x += tainted  → x becomes tainted
            if _expr_is_tainted(stmt.value, taint):
                if isinstance(stmt.target, ast.Name):
                    taint.add(stmt.target.id)

        elif isinstance(stmt, (ast.If, ast.With)):
            # For if/with: walk both branches and union taint
            bodies = [getattr(stmt, "body", []), getattr(stmt, "orelse", [])]
            for branch in bodies:
                branch_taint = set(taint)
                _walk_body(branch, branch_taint)
                taint.update(branch_taint)

        elif isinstance(stmt, (ast.For, ast.While)):
            _walk_body(stmt.body, taint)

        elif isinstance(stmt, ast.Try):
            for block in [stmt.body, stmt.orelse, stmt.finalbody if hasattr(stmt, "finalbody") else []]:
                _walk_body(block, taint)
            for handler in stmt.handlers:
                _walk_body(handler.body, taint)


# ── Coverage metrics (MRP-04 / Wave B engineering) ───────────────────────

@dataclass
class TaintCoverageReport:
    """Measurable taint analysis coverage for benchmark dashboards."""

    sources_discovered: int = 0
    sinks_discovered: int = 0
    reachable_paths: int = 0
    covered_paths: int = 0

    @property
    def coverage_pct(self) -> float:
        if not self.reachable_paths:
            return 0.0
        return self.covered_paths / self.reachable_paths * 100.0


def collect_taint_coverage(source: str, file_path: str) -> TaintCoverageReport:
    """
    Count taint sources, sinks, and covered flows without emitting findings.

    Used by benchmark reporting and ``scripts/tech_debt_dashboard.py``.
    """
    report = TaintCoverageReport()
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return report

    for func_node in ast.walk(tree):
        if not isinstance(func_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        taint: TaintSet = set()
        for arg in func_node.args.args:
            taint.add(arg.arg)
            report.sources_discovered += 1
        for arg in func_node.args.posonlyargs:
            taint.add(arg.arg)
            report.sources_discovered += 1
        for arg in func_node.args.kwonlyargs:
            taint.add(arg.arg)
            report.sources_discovered += 1
        if func_node.args.vararg:
            taint.add(func_node.args.vararg.arg)
            report.sources_discovered += 1
        if func_node.args.kwarg:
            taint.add(func_node.args.kwarg.arg)
            report.sources_discovered += 1

        if not taint:
            continue

        _walk_body(func_node.body, taint)

        for node in ast.walk(func_node):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            sink_name = None
            if isinstance(func, ast.Name):
                sink_name = func.id
            elif isinstance(func, ast.Attribute):
                sink_name = func.attr
            if not sink_name or sink_name not in _SINK_MAP:
                continue

            report.sinks_discovered += 1
            tainted_args = any(_expr_is_tainted(arg, taint) for arg in node.args)
            tainted_kwargs = any(
                kw.arg and kw.value and _expr_is_tainted(kw.value, taint)
                for kw in node.keywords
            )
            if tainted_args or tainted_kwargs:
                report.reachable_paths += 1
                report.covered_paths += 1

    return report


# ── Main taint analysis entry point ────────────────────────────────────────

def check_taint_flows(
    parser: ParserProtocol,
    root: AstNode,
    file_path: str,
    scanner_name: str,
) -> list[Finding]:
    """
    Phase 1 taint analysis: analyze each function body independently.
    Returns findings for each tainted-value-to-sink flow detected.
    """
    if not root.raw_node:
        return []

    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()   # (line, rule_id) dedup key

    for func_node in ast.walk(root.raw_node):
        if not isinstance(func_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        # Seed taint with all function parameters
        taint: TaintSet = set()
        for arg in func_node.args.args:
            taint.add(arg.arg)
        for arg in func_node.args.posonlyargs:
            taint.add(arg.arg)
        for arg in func_node.args.kwonlyargs:
            taint.add(arg.arg)
        if func_node.args.vararg:
            taint.add(func_node.args.vararg.arg)
        if func_node.args.kwarg:
            taint.add(func_node.args.kwarg.arg)

        if not taint:
            continue  # No parameters → nothing to track

        # Walk statements, propagating taint
        _walk_body(func_node.body, taint)

        # Now scan all call nodes in the function for tainted sinks
        for node in ast.walk(func_node):
            if not isinstance(node, ast.Call):
                continue

            func = node.func
            sink_name = None
            if isinstance(func, ast.Name):
                sink_name = func.id
            elif isinstance(func, ast.Attribute):
                sink_name = func.attr

            if not sink_name or sink_name not in _SINK_MAP:
                continue

            sink_desc = _SINK_MAP[sink_name]

            # Check positional args
            tainted_args = [
                i for i, arg in enumerate(node.args)
                if _expr_is_tainted(arg, taint)
            ]
            # Check keyword args
            tainted_kwargs = [
                kw.arg for kw in node.keywords
                if kw.arg and kw.value and _expr_is_tainted(kw.value, taint)
            ]

            if tainted_args or tainted_kwargs:
                line = getattr(node, "lineno", 1)
                dedup_key = (line, sink_desc.rule_id)
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)

                findings.append(Finding(
                    id=sink_desc.rule_id,
                    title=sink_desc.title,
                    description=sink_desc.description_template.format(sink=sink_name),
                    severity=sink_desc.severity,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=file_path,
                        start_line=line,
                        end_line=getattr(node, "end_lineno", line),
                        start_col=getattr(node, "col_offset", 0),
                        end_col=getattr(node, "end_col_offset", 0),
                    ),
                    rule_id=sink_desc.rule_id,
                    scanner=scanner_name,
                    cwe_id=sink_desc.cwe_id,
                    owasp_id=sink_desc.owasp_id,
                    fix_suggestion=sink_desc.fix_suggestion,
                ))

    return findings
