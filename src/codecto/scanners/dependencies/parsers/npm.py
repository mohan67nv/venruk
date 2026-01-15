"""
npm / package.json dependency parser.

Parses package.json (and optionally package-lock.json) to extract
the full dependency tree with resolved versions.
"""
from __future__ import annotations

import json
from pathlib import Path

from codecto.scanners.dependencies.parsers.pip import Dependency, _normalize


def parse_package_json(path: Path) -> list[Dependency]:
    """
    Parse a package.json file and extract all dependency specs.

    Covers:
    - dependencies (production)
    - devDependencies
    - peerDependencies
    - optionalDependencies
    """
    deps: list[Dependency] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deps

    for name, spec in data.get("dependencies", {}).items():
        deps.append(Dependency(
            name=_normalize(name),
            version_spec=_clean_npm_spec(spec),
            source_file=str(path),
            is_dev=False,
        ))

    for name, spec in data.get("devDependencies", {}).items():
        deps.append(Dependency(
            name=_normalize(name),
            version_spec=_clean_npm_spec(spec),
            source_file=str(path),
            is_dev=True,
        ))

    for name, spec in data.get("peerDependencies", {}).items():
        deps.append(Dependency(
            name=_normalize(name),
            version_spec=_clean_npm_spec(spec),
            source_file=str(path),
            is_dev=False,
        ))

    # Deduplicate by name
    seen: set[str] = set()
    unique: list[Dependency] = []
    for d in deps:
        if d.name not in seen:
            seen.add(d.name)
            unique.append(d)
    return unique


def parse_package_lock_json(path: Path) -> list[Dependency]:
    """
    Parse package-lock.json (v2/v3) for resolved/exact versions.

    Returns dependencies with pinned versions for more accurate CVE lookups.
    Falls back gracefully for old v1 lock files.
    """
    deps: list[Dependency] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deps

    lock_version = data.get("lockfileVersion", 1)

    if lock_version >= 2:
        # v2/v3: "packages" key has the full tree with resolved versions
        for pkg_path, pkg_data in data.get("packages", {}).items():
            if not pkg_path or pkg_path == "":
                continue  # Skip root entry
            # pkg_path is like "node_modules/lodash" or "node_modules/a/node_modules/b"
            name = pkg_path.split("node_modules/")[-1]
            version = pkg_data.get("version", "")
            is_dev = pkg_data.get("dev", False)
            deps.append(Dependency(
                name=_normalize(name),
                version_spec=f"=={version}" if version else "",
                source_file=str(path),
                is_dev=is_dev,
            ))
    else:
        # v1: "dependencies" flat map with resolved versions
        for name, pkg_data in data.get("dependencies", {}).items():
            version = pkg_data.get("version", "")
            deps.append(Dependency(
                name=_normalize(name),
                version_spec=f"=={version}" if version else "",
                source_file=str(path),
                is_dev=pkg_data.get("dev", False),
            ))

    # Deduplicate by name, keeping first occurrence (shallowest in tree)
    seen: set[str] = set()
    unique: list[Dependency] = []
    for d in deps:
        if d.name not in seen:
            seen.add(d.name)
            unique.append(d)
    return unique


def _clean_npm_spec(spec: str) -> str:
    """Normalize npm version specifiers for display."""
    if not isinstance(spec, str):
        return ""
    # Strip workspace:, file:, link: prefixes
    for prefix in ("workspace:", "file:", "link:", "npm:"):
        if spec.startswith(prefix):
            spec = spec[len(prefix):]
    return spec.strip()
