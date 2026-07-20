"""EEP import law — product.execution consumes coordinator/facade seams only.

Enforced rules (program §3, §10):
  * never import scanner internals (`venruk.scanners`, `venruk.stages`)
  * never import LLM providers directly — all LLM calls via ModelRouter
    (ENG-0111 `venruk.ai.router`)
  * never bypass the workspace seam (`venruk.pipeline` internals)
"""
from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "venruk" / "product" / "execution"

FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "venruk.scanners",
    "venruk.stages",
    "venruk.pipeline",
    "venruk.ai.providers",  # ModelRouter (ENG-0111) is the ONLY LLM seam
    "openai",
    "anthropic",
    "google.generativeai",
    "litellm",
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


def test_execution_package_exists() -> None:
    assert SRC.is_dir(), "product/execution package missing"
    assert (SRC / "facade.py").exists()


def test_execution_never_imports_forbidden_modules() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC.glob("*.py")):
        for module in _imports_of(py_file):
            if any(
                module == prefix or module.startswith(prefix + ".")
                for prefix in FORBIDDEN_PREFIXES
            ):
                violations.append(f"{py_file.name} imports {module}")
    assert not violations, "Import law violations:\n" + "\n".join(violations)


def test_execution_routes_guarded_by_feature_flag() -> None:
    routes = (
        Path(__file__).resolve().parents[2]
        / "src" / "venruk" / "dashboard" / "routes" / "execution_routes.py"
    )
    source = routes.read_text(encoding="utf-8")
    assert "is_product_enabled" in source
    assert '"product.execution"' in source
