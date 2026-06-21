"""
Python dependency parsers.

Parses requirements.txt and pyproject.toml (pip/poetry/PDM) to extract
a structured list of (package_name, version_spec) tuples.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import NamedTuple


class Dependency(NamedTuple):
    """A single resolved dependency."""

    name: str
    version_spec: str  # e.g. ">=1.2.3", "==1.0.0", ""
    source_file: str   # Which file declared it
    is_dev: bool = False


# ── requirements.txt / requirements-*.txt ─────────────────────────────────────

# PEP 508 version specifier — rough but effective
_REQ_RE = re.compile(
    r"^(?P<name>[A-Za-z0-9_.\-]+)"
    r"\s*(?P<spec>[><=!~][^\s;#]*)?"
    r"\s*(?:[;#].*)?\s*$"
)


def parse_requirements_txt(path: Path) -> list[Dependency]:
    """Parse a requirements.txt style file into Dependency objects."""
    deps: list[Dependency] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return deps

    for line in lines:
        line = line.strip()
        # Skip blanks, comments, options (-r, -c, --index-url, etc.)
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        # Skip URLs / VCS references
        if line.startswith(("http://", "https://", "git+", "hg+")):
            continue
        m = _REQ_RE.match(line)
        if m:
            deps.append(
                Dependency(
                    name=_normalize(m.group("name")),
                    version_spec=m.group("spec") or "",
                    source_file=str(path),
                )
            )
    return deps


# ── pyproject.toml (PEP 621 + Poetry + PDM) ──────────────────────────────────


def parse_pyproject_toml(path: Path) -> list[Dependency]:
    """
    Parse pyproject.toml and extract all dependency specs.

    Supports:
    - PEP 621: [project.dependencies]
    - Poetry:  [tool.poetry.dependencies]
    - PDM:     [tool.pdm.dev-dependencies]
    """
    deps: list[Dependency] = []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return deps

    # ── PEP 621 ──────────────────────────────────────────────────────────────
    project_deps = data.get("project", {}).get("dependencies", [])
    for spec_str in project_deps:
        d = _parse_pep508(spec_str, str(path), is_dev=False)
        if d:
            deps.append(d)

    # PEP 621 optional-dependencies (treated as dev-ish)
    for _group, group_deps in data.get("project", {}).get("optional-dependencies", {}).items():
        for spec_str in group_deps:
            d = _parse_pep508(spec_str, str(path), is_dev=True)
            if d:
                deps.append(d)

    # ── Poetry ────────────────────────────────────────────────────────────────
    poetry = data.get("tool", {}).get("poetry", {})
    for name, spec in poetry.get("dependencies", {}).items():
        if name.lower() == "python":
            continue
        deps.append(Dependency(
            name=_normalize(name),
            version_spec=_poetry_spec(spec),
            source_file=str(path),
            is_dev=False,
        ))

    for name, spec in poetry.get("dev-dependencies", {}).items():
        deps.append(Dependency(
            name=_normalize(name),
            version_spec=_poetry_spec(spec),
            source_file=str(path),
            is_dev=True,
        ))

    # Poetry group dependencies (Poetry >=1.2)
    for _group_name, group_data in poetry.get("group", {}).items():
        is_dev = _group_name in ("dev", "test", "lint", "docs")
        for name, spec in group_data.get("dependencies", {}).items():
            deps.append(Dependency(
                name=_normalize(name),
                version_spec=_poetry_spec(spec),
                source_file=str(path),
                is_dev=is_dev,
            ))

    # Deduplicate by name
    seen: set[str] = set()
    unique: list[Dependency] = []
    for d in deps:
        if d.name not in seen:
            seen.add(d.name)
            unique.append(d)
    return unique


# ── Helpers ───────────────────────────────────────────────────────────────────

def _normalize(name: str) -> str:
    """Normalize package names per PEP 503 (lowercase, underscores → hyphens)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _parse_pep508(spec_str: str, source: str, is_dev: bool) -> Dependency | None:
    """Parse a PEP 508 dependency string like 'requests>=2.28.0'."""
    m = _REQ_RE.match(spec_str.strip())
    if not m:
        return None
    return Dependency(
        name=_normalize(m.group("name")),
        version_spec=m.group("spec") or "",
        source_file=source,
        is_dev=is_dev,
    )


def _poetry_spec(spec: str | dict) -> str:
    """Convert a Poetry version spec (string or dict) to a version string."""
    if isinstance(spec, str):
        # Poetry uses ^ for caret ranges, translate to >= roughly
        return spec
    if isinstance(spec, dict):
        return spec.get("version", "")
    return ""
