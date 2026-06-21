from typing import List
import ast

from codecto.core.models import Finding, Severity, FindingCategory, ConfidenceLevel, Location
from codecto.parsers.base import ParserProtocol, AstNode

def check_sql_injection(parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str) -> List[Finding]:
    """
    Detects simple SQL injection patterns.
    E.g. cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
    For MVP, we look for 'execute' calls where the argument is an f-string or formatting.
    """
    findings = []
    
    # We only have native Python AST for this level of detail right now.
    # tree-sitter would need equivalent queries.
    if not root.raw_node:
        return findings

    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Call):
            # Check if it's a method call named 'execute'
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr == "execute":
                if node.args:
                    first_arg = node.args[0]
                    # If the first argument is a JoinedStr (f-string) or BinOp (%) or Call (.format)
                    is_vulnerable = False
                    if isinstance(first_arg, ast.JoinedStr):
                        is_vulnerable = True
                    elif isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, ast.Mod):
                        is_vulnerable = True
                    elif isinstance(first_arg, ast.Call) and isinstance(first_arg.func, ast.Attribute) and first_arg.func.attr == "format":
                        is_vulnerable = True
                        
                    if is_vulnerable:
                        findings.append(
                            Finding(
                                id="SAST-SQLI-001",
                                title="Potential SQL Injection",
                                description="Found 'execute' called with a dynamically formatted string. Use parameterized queries instead.",
                                severity=Severity.HIGH,
                                category=FindingCategory.SECURITY,
                                confidence=ConfidenceLevel.MEDIUM,
                                location=Location(
                                    file_path=file_path,
                                    start_line=getattr(node, "lineno", 1),
                                    end_line=getattr(node, "end_lineno", 1),
                                    start_col=getattr(node, "col_offset", 0),
                                    end_col=getattr(node, "end_col_offset", 0),
                                ),
                                rule_id="SAST-SQLI-001",
                                scanner=scanner_name,
                                cwe_id="CWE-89",
                                owasp_id="A03:2021",
                                fix_suggestion="Use parameterized queries or an ORM. Example: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
                            )
                        )
    return findings

def check_command_injection(parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str) -> List[Finding]:
    """
    Detects dangerous command injection sinks like os.system, subprocess.Popen, eval, exec.
    """
    findings = []
    
    if not root.raw_node:
        return findings

    dangerous_funcs = {"system", "popen", "eval", "exec"}

    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
                
            if func_name in dangerous_funcs:
                # Basic check: if the first arg is not a constant string, flag it
                is_dynamic = True
                if node.args and isinstance(node.args[0], ast.Constant):
                    is_dynamic = False
                    
                if is_dynamic:
                    findings.append(
                        Finding(
                            id="SAST-CMD-001",
                            title=f"Potential Command/Code Injection ({func_name})",
                            description=f"Found dynamic arguments passed to dangerous function '{func_name}'.",
                            severity=Severity.CRITICAL,
                            category=FindingCategory.SECURITY,
                            confidence=ConfidenceLevel.LOW, # High false positive rate without taint tracking
                            location=Location(
                                file_path=file_path,
                                start_line=getattr(node, "lineno", 1),
                                end_line=getattr(node, "end_lineno", 1),
                            ),
                            rule_id="SAST-CMD-001",
                            scanner=scanner_name,
                            cwe_id="CWE-78",
                            owasp_id="A03:2021",
                            fix_suggestion="Avoid passing user-controlled data to shell commands. Use subprocess with a list and shell=False instead.",
                        )
                    )
    return findings
