"""EKPP import law — product.knowledge consumes coordinator/facade seams only.

Enforced rules (program §3, §10):
  * never import scanner internals (`venruk.scanners`, `venruk.stages`)
  * never import LLM providers directly — ModelRouter (ENG-0111) only
  * never bypass the workspace seam (`venruk.pipeline` internals)
  * never duplicate PC-01 identity or PC-02 narrative classes
"""
from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "venruk" / "product" / "knowledge"

FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "venruk.scanners",
    "venruk.stages",
    "venruk.pipeline",
    "venruk.ai.providers",
    "openai",
    "anthropic",
    "google.generativeai",
    "litellm",
)

FORBIDDEN_CLASS_NAMES: frozenset[str] = frozenset(
    {"EngineeringIdentity", "NarrativeEngine"}
)


def _imports_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _class_defs_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]


def test_knowledge_package_exists() -> None:
    assert SRC.is_dir(), "product/knowledge package missing"
    assert (SRC / "facade.py").exists()


def test_knowledge_never_imports_forbidden_modules() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC.glob("*.py")):
        for module in _imports_of(py_file):
            if any(
                module == prefix or module.startswith(prefix + ".")
                for prefix in FORBIDDEN_PREFIXES
            ):
                violations.append(f"{py_file.name} imports {module}")
    assert not violations, "Import law violations:\n" + "\n".join(violations)


def test_knowledge_does_not_duplicate_pc01_pc02_classes() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC.glob("*.py")):
        for name in _class_defs_of(py_file):
            if name in FORBIDDEN_CLASS_NAMES:
                violations.append(f"{py_file.name} defines duplicate {name}")
    assert not violations, "PC-01/PC-02 duplicate violations:\n" + "\n".join(violations)


def test_knowledge_routes_guarded_by_feature_flag() -> None:
    routes = (
        Path(__file__).resolve().parents[2]
        / "src" / "venruk" / "dashboard" / "routes" / "knowledge_routes.py"
    )
    source = routes.read_text(encoding="utf-8")
    assert "is_product_enabled" in source
    assert '"product.knowledge"' in source


def test_export_uses_eng0406_not_bespoke_html() -> None:
    export_py = SRC / "export.py"
    source = export_py.read_text(encoding="utf-8")
    assert "venruk.reports.scan_report_renderer" in source
    assert "generate_from_scan_report" in source
    assert "venruk.reports.html" not in source
