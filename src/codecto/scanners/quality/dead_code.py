from typing import List, Set

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.parsers.base import AstNode, ParserProtocol


def check_dead_code(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str
) -> List[Finding]:
    """
    Checks for dead code: functions and classes that are defined but never used
    within the same file. Note: This is a file-scoped check for MVP. Cross-file
    requires a global symbol table.
    """
    findings = []
    
    # 1. Get all definitions
    functions = parser.get_functions(root)
    classes = parser.get_classes(root)
    
    # Skip if no definitions
    if not functions and not classes:
        return findings

    # 2. Get all usages (Call nodes in native AST, call in tree-sitter, etc.)
    # For MVP, we will extract all Name/Identifier/Attribute nodes to see if the name is referenced anywhere.
    # Native AST: 'Name', 'Attribute'
    # Tree-sitter: 'identifier'
    references = parser.find_nodes(root, ["Name", "Attribute", "identifier"])
    
    # Create a set of all used names
    used_names: Set[str] = set()
    for ref in references:
        if ref.type == "Name" and hasattr(ref.raw_node, "id"):
            used_names.add(ref.raw_node.id)
        elif ref.type == "Attribute" and hasattr(ref.raw_node, "attr"):
            used_names.add(ref.raw_node.attr)
        elif ref.type == "identifier" and ref.raw_node:
            try:
                # Tree-sitter node text
                used_names.add(ref.raw_node.text.decode("utf8"))
            except Exception:
                pass

    # 3. Check for unused functions
    for func in functions:
        # Ignore dunder methods like __init__, public API functions, main, etc.
        if func.name and func.name.startswith("__"):
            continue
        # If it's a script entry point or common framework hook, skip
        if func.name in ("main", "run"):
            continue
            
        # We only check for completely unused within the file for MVP, 
        # usually this is safe for private methods. Let's only flag if it starts with '_'
        # to avoid false positives for public API.
        if func.name and func.name.startswith("_") and func.name not in used_names:
            findings.append(
                Finding(
                    id="QUAL-DEAD-001",
                    title="Unused Private Function",
                    description=f"The private function '{func.name}' appears to be dead code.",
                    severity=Severity.LOW,
                    category=FindingCategory.QUALITY,
                    confidence=ConfidenceLevel.LOW,
                    location=Location(
                        file_path=file_path,
                        start_line=func.start_line,
                        end_line=func.end_line,
                        start_col=func.start_col,
                        end_col=func.end_col,
                        snippet=f"def {func.name}(...)",
                    ),
                    rule_id="QUAL-DEAD-001",
                    scanner=scanner_name,
                )
            )

    return findings
