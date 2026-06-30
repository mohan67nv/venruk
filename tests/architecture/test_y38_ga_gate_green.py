"""
Y38 — 2031 GA gate: zero post-RC skip debt in gate paths.

Verifies that Y37 RC tech-debt skips have been cleared and the suite
reports no skipped tests tagged post-2031-RC in critical paths.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

POST_RC_SKIP_MARKER = "post-2031-RC"
POST_RC_SKIP_RE = re.compile(
    r"(?:@pytest\.mark\.skip\s*\(|pytestmark\s*=\s*pytest\.mark\.skip\s*\()"
    r"[^)]*"
    + re.escape(POST_RC_SKIP_MARKER),
    re.MULTILINE | re.DOTALL,
)


def _gate_test_files() -> list[Path]:
    paths_file = REPO_ROOT / "scripts" / "ci" / "test-gate-paths.txt"
    lines = paths_file.read_text(encoding="utf-8").splitlines()
    files: list[Path] = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        path = REPO_ROOT / line
        if path.is_dir():
            files.extend(sorted(path.rglob("test_*.py")))
        elif path.is_file():
            files.append(path)
    return files


def test_y38_gate_no_post_rc_skip_markers_in_gate_paths() -> None:
    """Gate-path test files must not contain post-2031-RC skip decorators."""
    offenders: list[str] = []
    for path in _gate_test_files():
        if not path.is_file() or path.suffix != ".py":
            continue
        text = path.read_text(encoding="utf-8")
        if POST_RC_SKIP_RE.search(text):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert not offenders, f"post-2031-RC skips remain in gate paths: {offenders}"


def test_y38_gate_architecture_tests_present() -> None:
    arch = REPO_ROOT / "tests" / "architecture"
    required = [
        "test_2031_architecture_green.py",
        "test_2031_architecture_red.py",
        "test_2031_persona_matrix_green.py",
        "test_y38_ga_gate_green.py",
    ]
    missing = [name for name in required if not (arch / name).exists()]
    assert not missing, f"Missing Y37/Y38 architecture tests: {missing}"
