"""Architecture import law helpers — Face S2 CI gate."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src" / "venruk"
WEB_WIDGETS_ROOT = SRC_ROOT / "dashboard" / "web" / "src" / "components" / "widgets"
WEB_SRC_ROOT = SRC_ROOT / "dashboard" / "web" / "src"


@dataclass(frozen=True)
class ImportViolation:
    path: Path
    imported: str
    rule: str


def iter_python_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if p.is_file())


def iter_ts_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.suffix in {".ts", ".tsx"} and p.is_file())


def module_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def check_forbidden_imports(
    paths: list[Path],
    *,
    forbidden_prefixes: tuple[str, ...],
    rule: str,
) -> list[ImportViolation]:
    violations: list[ImportViolation] = []
    for path in paths:
        for imported in sorted(module_imports(path)):
            if any(imported == prefix or imported.startswith(f"{prefix}.") for prefix in forbidden_prefixes):
                violations.append(ImportViolation(path=path, imported=imported, rule=rule))
    return violations


def check_ts_forbidden_patterns(paths: list[Path]) -> list[str]:
    forbidden_snippets = (
        "src/venruk/",
        "from venruk.",
        "import venruk.",
        'fetch("',
        "fetch('",
    )
    failures: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for snippet in forbidden_snippets:
            if snippet in text:
                failures.append(f"{path}: forbidden pattern {snippet!r}")
    return failures


def validate_projection_layer() -> list[ImportViolation]:
    root = SRC_ROOT / "projections"
    return check_forbidden_imports(
        iter_python_files(root),
        forbidden_prefixes=(
            "venruk.scanners",
            "venruk.pipeline",
            "venruk.stages",
            "venruk.app",
        ),
        rule="projection must not import compute/app layers",
    )


def validate_composition_layer() -> list[ImportViolation]:
    path = SRC_ROOT / "platform" / "composition.py"
    return check_forbidden_imports(
        [path],
        forbidden_prefixes=("venruk.scanners", "venruk.pipeline", "venruk.stages"),
        rule="composition must not import compute layers",
    )


def validate_dashboard_surface() -> list[ImportViolation]:
    root = SRC_ROOT / "dashboard"
    return check_forbidden_imports(
        iter_python_files(root),
        forbidden_prefixes=("venruk.scanners", "venruk.pipeline", "venruk.stages"),
        rule="dashboard surface must not import compute/scanner layers",
    )


def validate_product_layer() -> list[ImportViolation]:
    """Sprint 9 — product layer consumes coordinators/services only, never compute."""
    root = SRC_ROOT / "product"
    if not root.exists():
        return []
    return check_forbidden_imports(
        iter_python_files(root),
        forbidden_prefixes=(
            "venruk.scanners",
            "venruk.pipeline",
            "venruk.stages",
        ),
        rule="product layer must not import compute/scanner/pipeline layers",
    )
