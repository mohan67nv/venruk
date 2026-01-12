from typing import List
import ast

from codecto.core.models import Finding, Severity, FindingCategory, ConfidenceLevel, Location
from codecto.parsers.base import ParserProtocol, AstNode

def check_hardcoded_credentials(parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str) -> List[Finding]:
    """
    Detects hardcoded credentials in AST (e.g., password = "my_secret_password").
    Unlike regex scanning, this looks for variable names that imply secrets
    being assigned a string literal.
    """
    findings = []
    
    if not root.raw_node:
        return findings

    secret_keywords = {"password", "passwd", "secret", "token", "api_key", "apikey"}

    for node in ast.walk(root.raw_node):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    var_name = target.id.lower()
                    if any(keyword in var_name for keyword in secret_keywords):
                        # Check if it's assigned a string literal (not a function call or variable)
                        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                            # Ensure it's not empty string or generic placeholder
                            val = node.value.value
                            if len(val) > 3 and val not in ("xxx", "dummy", "test"):
                                findings.append(
                                    Finding(
                                        id="SAST-HARDCODED-001",
                                        title="Hardcoded Credential Assignment",
                                        description=f"Variable '{target.id}' is assigned a hardcoded string literal.",
                                        severity=Severity.HIGH,
                                        category=FindingCategory.SECURITY,
                                        confidence=ConfidenceLevel.HIGH,
                                        location=Location(
                                            file_path=file_path,
                                            start_line=getattr(node, "lineno", 1),
                                            end_line=getattr(node, "end_lineno", 1),
                                        ),
                                        rule_id="SAST-HARDCODED-001",
                                        scanner=scanner_name,
                                        cwe_id="CWE-798",
                                        owasp_id="A07:2021",
                                        fix_suggestion=f"Load '{target.id}' from an environment variable using os.environ.get('{target.id.upper()}') or a secrets manager.",
                                    )
                                )
    return findings
