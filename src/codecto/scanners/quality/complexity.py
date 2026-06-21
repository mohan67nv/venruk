from typing import List

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.parsers.base import AstNode, ParserProtocol


def check_complexity(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str, threshold: int = 10
) -> List[Finding]:
    """
    Checks the cyclomatic complexity of all functions in the file.
    Returns findings for functions that exceed the threshold.
    """
    findings = []
    
    # Python AST specific decision nodes
    # For tree-sitter, we map equivalents
    decision_node_types = {
        # Native Python AST
        "If", "For", "While", "And", "Or", "ExceptHandler", "With", "IfExp",
        # Tree-sitter Python
        "if_statement", "for_statement", "while_statement", "boolean_operator", 
        "except_clause", "with_statement", "conditional_expression"
    }

    functions = parser.get_functions(root)
    for func in functions:
        # Base complexity is 1
        complexity = 1
        
        # Find all decision nodes within this function
        decision_nodes = parser.find_nodes(func, list(decision_node_types))
        complexity += len(decision_nodes)

        if complexity > threshold:
            findings.append(
                Finding(
                    id="QUAL-COMPLEX-001",
                    title="High Cyclomatic Complexity",
                    description=f"Function '{func.name}' has a cyclomatic complexity of {complexity} (threshold: {threshold}).",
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

    return findings
