from __future__ import annotations

from typing import Any

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.parsers.base import AstNode, ParserProtocol


def check_length(
    parser: ParserProtocol, root: AstNode, file_path: str, scanner_name: str, config: dict[str, Any]
) -> list[Finding]:
    """
    Checks the length of files, functions, and classes against thresholds.
    """
    findings = []

    max_file_length = config.get("max_file_length", 500)
    max_function_length = config.get("max_function_length", 50)
    max_class_length = config.get("max_class_length", 300)

    # 1. File Length Check
    file_length = root.end_line - root.start_line + 1
    if file_length > max_file_length:
        findings.append(
            Finding(
                id="QUAL-LEN-001",
                title="File Too Long",
                description=f"File {file_path} is {file_length} lines long (threshold: {max_file_length}).",
                severity=Severity.LOW,
                category=FindingCategory.QUALITY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(
                    file_path=file_path,
                    start_line=1,
                    end_line=root.end_line,
                ),
                rule_id="QUAL-LEN-001",
                scanner=scanner_name,
            )
        )

    # 2. Function Length Check
    functions = parser.get_functions(root)
    for func in functions:
        func_length = func.end_line - func.start_line + 1
        if func_length > max_function_length:
            findings.append(
                Finding(
                    id="QUAL-LEN-002",
                    title="Function Too Long",
                    description=f"Function '{func.name}' is {func_length} lines long (threshold: {max_function_length}).",
                    severity=Severity.LOW,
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
                    rule_id="QUAL-LEN-002",
                    scanner=scanner_name,
                )
            )

    # 3. Class Length Check
    classes = parser.get_classes(root)
    for cls in classes:
        cls_length = cls.end_line - cls.start_line + 1
        if cls_length > max_class_length:
            findings.append(
                Finding(
                    id="QUAL-LEN-003",
                    title="Class Too Long",
                    description=f"Class '{cls.name}' is {cls_length} lines long (threshold: {max_class_length}).",
                    severity=Severity.LOW,
                    category=FindingCategory.QUALITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=file_path,
                        start_line=cls.start_line,
                        end_line=cls.end_line,
                        start_col=cls.start_col,
                        end_col=cls.end_col,
                        snippet=f"class {cls.name}(...)",
                    ),
                    rule_id="QUAL-LEN-003",
                    scanner=scanner_name,
                )
            )

    return findings
