import ast
import math
from typing import Any

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.parsers.base import AstNode, ParserProtocol


def _get_cognitive_complexity(func_node: Any) -> int:
    """Basic cognitive complexity calculation using Python ast."""
    if not isinstance(func_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 1

    complexity = 0

    def walk_node(node: ast.AST, depth: int) -> None:
        nonlocal complexity
        decision_nodes = (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.IfExp, ast.BoolOp)
        
        if isinstance(node, decision_nodes):
            complexity += 1 + depth
            depth += 1
        elif isinstance(node, ast.Break) or isinstance(node, ast.Continue):
            complexity += 1

        for child in ast.iter_child_nodes(node):
            walk_node(child, depth)

    walk_node(func_node, 0)
    return complexity


def check_complexity(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str, config: dict[str, Any]
) -> list[Finding]:
    """
    Checks the cyclomatic complexity, cognitive complexity, and Maintainability Index.
    """
    findings = []
    
    cyclo_threshold = config.get("complexity_threshold", 15)
    cog_threshold = config.get("cognitive_complexity_threshold", 20)

    # Native Python AST decision nodes
    decision_node_types = {
        "If", "For", "While", "And", "Or", "ExceptHandler", "With", "IfExp",
        # Tree-sitter Python
        "if_statement", "for_statement", "while_statement", "boolean_operator",
        "except_clause", "with_statement", "conditional_expression"
    }

    functions = parser.get_functions(root)
    file_cyclo_complexity = 1
    
    for func in functions:
        cyclo_comp = 1
        decision_nodes = parser.find_nodes(func, list(decision_node_types))
        cyclo_comp += len(decision_nodes)
        file_cyclo_complexity += cyclo_comp

        # Cyclomatic Complexity Check
        if cyclo_comp > cyclo_threshold:
            findings.append(
                Finding(
                    id="QUAL-COMPLEX-001",
                    title="High Cyclomatic Complexity",
                    description=f"Function '{func.name}' has a cyclomatic complexity of {cyclo_comp} (threshold: {cyclo_threshold}).",
                    severity=Severity.MEDIUM,
                    category=FindingCategory.QUALITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=file_path,
                        start_line=func.start_line,
                        end_line=func.end_line,
                        start_col=func.start_col,
                        end_col=func.end_col,
                        snippet=f"def {func.name}(...)",
                    ),
                    rule_id="QUAL-COMPLEX-001",
                    scanner=scanner_name,
                )
            )

        # Cognitive Complexity Check (only if raw_node is an ast.AST)
        if hasattr(func.raw_node, "_ast"):
            pass # tree-sitter fallback
        elif isinstance(func.raw_node, ast.AST):
            cog_comp = _get_cognitive_complexity(func.raw_node)
            if cog_comp > cog_threshold:
                findings.append(
                    Finding(
                        id="QUAL-COMPLEX-002",
                        title="High Cognitive Complexity",
                        description=f"Function '{func.name}' has a cognitive complexity of {cog_comp} (threshold: {cog_threshold}).",
                        severity=Severity.MEDIUM,
                        category=FindingCategory.QUALITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(
                            file_path=file_path,
                            start_line=func.start_line,
                            end_line=func.end_line,
                            start_col=func.start_col,
                            end_col=func.end_col,
                            snippet=f"def {func.name}(...)",
                        ),
                        rule_id="QUAL-COMPLEX-002",
                        scanner=scanner_name,
                    )
                )

    # Maintainability Index Calculation (File Level)
    # MI = 171 - 5.2 * ln(HV) - 0.23 * CC - 16.2 * ln(LOC)
    # Approximation: HV ~ LOC * 50
    loc = max(1, root.end_line - root.start_line + 1)
    hv = loc * 50
    mi = 171 - 5.2 * math.log(hv) - 0.23 * file_cyclo_complexity - 16.2 * math.log(loc)
    mi = max(0.0, min(100.0, (mi * 100) / 171)) # Normalize 0-100

    if mi < 50:
        findings.append(
            Finding(
                id="QUAL-COMPLEX-003",
                title="Low Maintainability Index",
                description=f"File {file_path} has a Maintainability Index of {mi:.1f}/100 (Threshold: 50). Consider refactoring to reduce size and complexity.",
                severity=Severity.MEDIUM,
                category=FindingCategory.QUALITY,
                confidence=ConfidenceLevel.MEDIUM,
                location=Location(
                    file_path=file_path,
                    start_line=root.start_line,
                    end_line=root.end_line,
                ),
                rule_id="QUAL-COMPLEX-003",
                scanner=scanner_name,
            )
        )

    return findings
