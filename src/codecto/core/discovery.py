"""
Discovery engine — auto-detects language, framework, and package manager.

Scans the project directory to build a ProjectManifest describing
the codebase composition. This drives which plugins to activate.
"""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path
from typing import Any

from codecto.core.constants import (
    CONFIG_EXTENSIONS,
    DEFAULT_EXCLUDES,
    DOCKER_FILE_NAMES,
    EXTENSION_TO_LANGUAGE,
    FRAMEWORK_MARKERS,
    IAC_EXTENSIONS,
    IAC_FILE_NAMES,
    K8S_API_VERSIONS,
    PACKAGE_MANAGER_FILES,
)
from codecto.core.models import ProjectManifest
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


def discover_project(
    root_path: Path,
    excludes: list[str] | None = None,
    max_file_size_kb: int = 1024,
) -> ProjectManifest:
    """
    Analyze a project directory and build a ProjectManifest.

    Walks the directory tree (respecting excludes), categorizes files by
    language, detects frameworks and package managers.

    Args:
        root_path: Root directory of the project to analyze.
        excludes: Glob patterns to exclude. Uses DEFAULT_EXCLUDES if None.
        max_file_size_kb: Skip files larger than this (in KB).

    Returns:
        A ProjectManifest describing the project.
    """
    if excludes is None:
        excludes = list(DEFAULT_EXCLUDES)

    manifest = ProjectManifest(root_path=str(root_path))

    lang_counter: Counter[str] = Counter()
    total_lines = 0
    source_files: list[str] = []
    config_files: list[str] = []
    iac_files: list[str] = []
    docker_files: list[str] = []
    k8s_files: list[str] = []
    file_count = 0

    detected_frameworks: set[str] = set()
    detected_pkg_managers: set[str] = set()

    max_bytes = max_file_size_kb * 1024

    for dirpath, dirnames, filenames in os.walk(root_path):
        # Prune excluded directories in-place
        rel_dir = os.path.relpath(dirpath, root_path)
        dirnames[:] = [
            d for d in dirnames
            if not _should_exclude(os.path.join(rel_dir, d) + "/", excludes)
        ]

        for filename in filenames:
            rel_path = os.path.join(rel_dir, filename)
            if rel_path.startswith("./"):
                rel_path = rel_path[2:]

            if _should_exclude(rel_path, excludes):
                continue

            full_path = os.path.join(dirpath, filename)

            # Skip oversized files
            try:
                file_size = os.path.getsize(full_path)
                if file_size > max_bytes:
                    continue
            except OSError:
                continue

            file_count += 1
            ext = os.path.splitext(filename)[1].lower()

            # ── Detect language ──
            if ext in EXTENSION_TO_LANGUAGE:
                language = EXTENSION_TO_LANGUAGE[ext]
                lang_counter[language] += 1
                source_files.append(rel_path)

                # Count lines (fast, just count newlines)
                try:
                    with open(full_path, "rb") as f:
                        total_lines += f.read().count(b"\n")
                except OSError:
                    pass

            # ── Detect config files ──
            if ext in CONFIG_EXTENSIONS or filename.startswith("."):
                config_files.append(rel_path)

            # ── Detect IaC files ──
            if ext in IAC_EXTENSIONS or filename in IAC_FILE_NAMES:
                iac_files.append(rel_path)

            # ── Detect Docker files ──
            if filename in DOCKER_FILE_NAMES or filename.startswith("Dockerfile"):
                docker_files.append(rel_path)

            # ── Detect package managers ──
            if filename in PACKAGE_MANAGER_FILES:
                detected_pkg_managers.add(PACKAGE_MANAGER_FILES[filename])

            # ── Detect frameworks (by filename) ──
            for fw_name, markers in FRAMEWORK_MARKERS.items():
                if "file" in markers and filename == markers["file"]:
                    detected_frameworks.add(fw_name)

    # ── Detect K8s files (need to peek at content) ──
    for config_file in config_files:
        if config_file.endswith((".yml", ".yaml")):
            full_path = os.path.join(str(root_path), config_file)
            if _looks_like_k8s(full_path):
                k8s_files.append(config_file)

    # ── Detect frameworks from package.json ──
    package_json_path = root_path / "package.json"
    if package_json_path.exists():
        detected_frameworks.update(_detect_js_frameworks(package_json_path))

    # ── Calculate language percentages ──
    total_source = sum(lang_counter.values())
    if total_source > 0:
        manifest.languages = {
            lang: round((count / total_source) * 100, 1)
            for lang, count in lang_counter.most_common()
        }

    manifest.frameworks = sorted(detected_frameworks)
    manifest.package_managers = sorted(detected_pkg_managers)
    manifest.file_count = file_count
    manifest.line_count = total_lines
    manifest.source_files = source_files
    manifest.config_files = config_files
    manifest.iac_files = iac_files
    manifest.docker_files = docker_files
    manifest.k8s_files = k8s_files

    logger.info(
        "project_discovered",
        files=file_count,
        lines=total_lines,
        languages=list(manifest.languages.keys()),
        frameworks=manifest.frameworks,
        package_managers=manifest.package_managers,
    )

    return manifest


def _should_exclude(rel_path: str, excludes: list[str]) -> bool:
    """Check if a relative path matches any exclude pattern."""
    for pattern in excludes:
        # Simple pattern matching (not full glob for performance)
        if pattern.endswith("/"):
            # Directory pattern
            if pattern.rstrip("/") in rel_path.split(os.sep):
                return True
        elif pattern.startswith("*."):
            # Extension pattern
            if rel_path.endswith(pattern[1:]):
                return True
        elif pattern in rel_path:
            return True
    return False


def _looks_like_k8s(file_path: str) -> bool:
    """Quick check if a YAML file looks like a Kubernetes manifest."""
    try:
        with open(file_path, "r", errors="ignore") as f:
            head = f.read(500)
            return any(api in head for api in K8S_API_VERSIONS)
    except OSError:
        return False


def _detect_js_frameworks(package_json_path: Path) -> set[str]:
    """Detect JavaScript frameworks from package.json dependencies."""
    import json

    frameworks: set[str] = set()
    try:
        with open(package_json_path) as f:
            data = json.load(f)

        all_deps = {}
        all_deps.update(data.get("dependencies", {}))
        all_deps.update(data.get("devDependencies", {}))

        for fw_name, markers in FRAMEWORK_MARKERS.items():
            if "package" in markers and markers["package"] in all_deps:
                frameworks.add(fw_name)

    except (json.JSONDecodeError, OSError):
        pass

    return frameworks
