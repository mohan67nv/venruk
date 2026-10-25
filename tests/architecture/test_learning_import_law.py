"""OLP import law — product.learning consumes coordinator/facade seams only.

Enforced rules (program §3, §10):
  * never import scanner internals
  * never implement ENG-09xx (Gen10 guard is separate)
  * never duplicate LearningFabric orchestration outside Gen3
  * single memory store path via intelligence.memory_store bindings
"""
from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "venruk" / "product" / "learning"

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

FORBIDDEN_CLASS_NAMES: frozenset[str] = frozenset({"LearningFabric"})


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


def test_learning_package_exists() -> None:
    assert SRC.is_dir(), "product/learning package missing"
    assert (SRC / "facade.py").exists()
    assert (SRC / "outcome_runtime.py").exists()


def test_learning_never_imports_forbidden_modules() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC.glob("*.py")):
        for module in _imports_of(py_file):
            if any(
                module == prefix or module.startswith(prefix + ".")
                for prefix in FORBIDDEN_PREFIXES
            ):
                violations.append(f"{py_file.name} imports {module}")
    assert not violations, "Import law violations:\n" + "\n".join(violations)


def test_learning_does_not_duplicate_learning_fabric() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC.glob("*.py")):
        for name in _class_defs_of(py_file):
            if name in FORBIDDEN_CLASS_NAMES:
                violations.append(f"{py_file.name} defines duplicate {name}")
    assert not violations, "LearningFabric duplicate violations:\n" + "\n".join(violations)


def test_learning_routes_guarded_by_feature_flag() -> None:
    routes = (
        Path(__file__).resolve().parents[2]
        / "src" / "venruk" / "dashboard" / "routes" / "learning_routes.py"
    )
    source = routes.read_text(encoding="utf-8")
    assert "is_product_enabled" in source
    assert "product.learning" in source
