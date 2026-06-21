"""
Dependency parsers — public API.
"""
from __future__ import annotations

from codecto.scanners.dependencies.parsers.npm import (
    parse_package_json,
    parse_package_lock_json,
)
from codecto.scanners.dependencies.parsers.pip import (
    Dependency,
    parse_pyproject_toml,
    parse_requirements_txt,
)

__all__ = [
    "Dependency",
    "parse_package_json",
    "parse_package_lock_json",
    "parse_pyproject_toml",
    "parse_requirements_txt",
]
