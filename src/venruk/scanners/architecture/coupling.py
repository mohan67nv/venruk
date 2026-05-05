"""
God object and SRP (Single Responsibility Principle) violation detection.

Heuristics:
- God module: a module with too many public functions/classes (high Ce + high size)
- God class: a class with too many public methods and too many attributes
- SRP violation: a class with methods touching unrelated concerns (detected via
  distinct attribute groups or by high method count with heterogeneous naming)
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

# ── Thresholds ─────────────────────────────────────────────────────────────────

#: A class with this many or more public methods is a candidate "god object"
GOD_CLASS_METHOD_THRESHOLD = 20

#: A class with this many or more instance attributes is a candidate "god object"
GOD_CLASS_ATTR_THRESHOLD = 15

#: A module with this many public top-level definitions is a "god module"
GOD_MODULE_DEF_THRESHOLD = 30

#: A class with methods in this many or more distinct "concern groups" may violate SRP
#: Groups detected by common prefixes in method names (get_*, set_*, save_*, load_*, etc.)
SRP_CONCERN_THRESHOLD = 5


@dataclass
class ClassMetrics:
    """Metrics for a single class definition."""

    name: str
    file_path: str
    start_line: int
    end_line: int
    public_method_count: int = 0
    instance_attr_count: int = 0
    concern_groups: list[str] = field(default_factory=list)

    @property
    def is_god_class(self) -> bool:
        return (
            self.public_method_count >= GOD_CLASS_METHOD_THRESHOLD
            or self.instance_attr_count >= GOD_CLASS_ATTR_THRESHOLD
        )

    @property
    def has_srp_violation(self) -> bool:
        return len(self.concern_groups) >= SRP_CONCERN_THRESHOLD


@dataclass
class ModuleMetrics:
    """Metrics for a single Python module."""

    name: str
    file_path: str
    public_def_count: int = 0

    @property
    def is_god_module(self) -> bool:
        return self.public_def_count >= GOD_MODULE_DEF_THRESHOLD


def analyse_class_metrics(source: str, file_path: str) -> list[ClassMetrics]:
    """
    Parse a Python source string and compute metrics for every class.

    Returns a list of ClassMetrics, one per class definition found.
    """
    metrics: list[ClassMetrics] = []

    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return metrics

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue

        methods: list[str] = []
        attrs: set[str] = set()

        for item in node.body:
            # Count public methods
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not item.name.startswith("_"):
                    methods.append(item.name)
                # Scan __init__ for self.x = ... attribute assignments
                if item.name == "__init__":
                    for stmt in ast.walk(item):
                        if (
                            isinstance(stmt, ast.Assign)
                            and len(stmt.targets) == 1
                            and isinstance(stmt.targets[0], ast.Attribute)
                            and isinstance(stmt.targets[0].value, ast.Name)
                            and stmt.targets[0].value.id == "self"
                        ):
                            attrs.add(stmt.targets[0].attr)

        # Detect concern groups via method name prefixes
        concern_groups = _detect_concern_groups(methods)

        metrics.append(ClassMetrics(
            name=node.name,
            file_path=file_path,
            start_line=node.lineno,
            end_line=node.end_lineno or node.lineno,
            public_method_count=len(methods),
            instance_attr_count=len(attrs),
            concern_groups=concern_groups,
        ))

    return metrics


def analyse_module_metrics(source: str, file_path: str) -> ModuleMetrics:
    """Analyse a module for top-level public definitions count."""
    name = Path(file_path).stem

    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return ModuleMetrics(name=name, file_path=file_path)

    count = 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                count += 1
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and not target.id.startswith("_"):
                    count += 1

    return ModuleMetrics(name=name, file_path=file_path, public_def_count=count)


def _detect_concern_groups(method_names: list[str]) -> list[str]:
    """
    Group method names by their leading verb/prefix to detect mixed concerns.

    Example groups:
    - "get": get_user, get_order, get_payment
    - "save": save_user, save_order
    - "send": send_email, send_notification
    - "render": render_page, render_header

    Returns the list of distinct group prefixes found.
    """
    prefix_map: dict[str, int] = {}
    for name in method_names:
        # Split on underscore to get verb prefix
        parts = name.split("_", 1)
        prefix = parts[0] if len(parts) > 1 else name
        prefix_map[prefix] = prefix_map.get(prefix, 0) + 1

    # Only count prefixes that appear at least twice (a single get_ method is fine)
    return [p for p, count in prefix_map.items() if count >= 2 and len(p) > 2]
