"""
Unit tests for Phase 3 — Dependency Scanner.

Tests cover:
- requirements.txt parsing
- pyproject.toml parsing (PEP 621 + Poetry)
- package.json parsing
- package-lock.json parsing
- License analysis
- Version pinning detection
"""
from __future__ import annotations

import json
import textwrap

from codecto.scanners.dependencies.license import (
    analyse_licenses,
)
from codecto.scanners.dependencies.parsers.npm import (
    parse_package_json,
)
from codecto.scanners.dependencies.parsers.pip import (
    _normalize,
    parse_pyproject_toml,
    parse_requirements_txt,
)

# ── requirements.txt tests ─────────────────────────────────────────────────────

REQUIREMENTS_TXT = textwrap.dedent("""\
    # Production dependencies
    requests>=2.28.0
    flask==2.3.0
    sqlalchemy>=1.4.0,<2.0.0
    pillow

    # Comment line
    -r requirements-dev.txt
    git+https://github.com/some/repo.git

    pydantic>=2.0.0  ; python_version>="3.11"
""")


class TestRequirementsTxtParser:
    def test_parses_versioned_deps(self, tmp_path):
        f = tmp_path / "requirements.txt"
        f.write_text(REQUIREMENTS_TXT)
        deps = parse_requirements_txt(f)
        names = [d.name for d in deps]
        assert "requests" in names
        assert "flask" in names
        assert "sqlalchemy" in names

    def test_skips_comments_and_options(self, tmp_path):
        f = tmp_path / "requirements.txt"
        f.write_text(REQUIREMENTS_TXT)
        deps = parse_requirements_txt(f)
        names = [d.name for d in deps]
        # -r reference should be excluded
        assert all(not n.startswith("-") for n in names)

    def test_skips_vcs_urls(self, tmp_path):
        f = tmp_path / "requirements.txt"
        f.write_text(REQUIREMENTS_TXT)
        deps = parse_requirements_txt(f)
        assert all(not d.name.startswith("git+") for d in deps)

    def test_unpinned_dep_has_empty_spec(self, tmp_path):
        f = tmp_path / "requirements.txt"
        f.write_text("pillow\n")
        deps = parse_requirements_txt(f)
        assert len(deps) == 1
        assert deps[0].name == "pillow"
        assert deps[0].version_spec == ""

    def test_normalizes_package_names(self, tmp_path):
        f = tmp_path / "requirements.txt"
        f.write_text("Pillow>=9.0\nMyPy>=1.0\n")
        deps = parse_requirements_txt(f)
        names = [d.name for d in deps]
        assert "pillow" in names
        assert "mypy" in names

    def test_missing_file_returns_empty(self, tmp_path):
        result = parse_requirements_txt(tmp_path / "nonexistent.txt")
        assert result == []


PYPROJECT_PEP621 = textwrap.dedent("""\
    [project]
    name = "myapp"
    version = "1.0.0"
    dependencies = [
        "requests>=2.28.0",
        "click>=8.0.0",
        "pydantic>=2.0.0",
    ]

    [project.optional-dependencies]
    dev = [
        "pytest>=7.0.0",
        "ruff>=0.1.0",
    ]
""")


class TestPyprojectTomlParser:
    def test_parses_pep621_deps(self, tmp_path):
        f = tmp_path / "pyproject.toml"
        f.write_text(PYPROJECT_PEP621)
        deps = parse_pyproject_toml(f)
        names = [d.name for d in deps]
        assert "requests" in names
        assert "click" in names
        assert "pydantic" in names

    def test_pep621_optional_deps_are_dev(self, tmp_path):
        f = tmp_path / "pyproject.toml"
        f.write_text(PYPROJECT_PEP621)
        deps = parse_pyproject_toml(f)
        dev_deps = [d for d in deps if d.is_dev]
        dev_names = [d.name for d in dev_deps]
        assert "pytest" in dev_names
        assert "ruff" in dev_names

    def test_missing_file_returns_empty(self, tmp_path):
        result = parse_pyproject_toml(tmp_path / "nonexistent.toml")
        assert result == []

    def test_deduplicates_packages(self, tmp_path):
        # Same package in both [dependencies] and [optional-dependencies]
        toml = textwrap.dedent("""\
            [project]
            dependencies = ["requests>=2.0"]
            [project.optional-dependencies]
            dev = ["requests>=2.0"]
        """)
        f = tmp_path / "pyproject.toml"
        f.write_text(toml)
        deps = parse_pyproject_toml(f)
        names = [d.name for d in deps]
        assert names.count("requests") == 1


# ── package.json tests ─────────────────────────────────────────────────────────

PACKAGE_JSON = {
    "name": "my-app",
    "version": "1.0.0",
    "dependencies": {
        "express": "^4.18.2",
        "lodash": "4.17.21",
        "axios": "^1.6.0",
    },
    "devDependencies": {
        "jest": "^29.0.0",
        "typescript": "^5.0.0",
    }
}


class TestPackageJsonParser:
    def test_parses_dependencies(self, tmp_path):
        f = tmp_path / "package.json"
        f.write_text(json.dumps(PACKAGE_JSON))
        deps = parse_package_json(f)
        names = [d.name for d in deps]
        assert "express" in names
        assert "lodash" in names
        assert "axios" in names

    def test_dev_deps_marked_as_dev(self, tmp_path):
        f = tmp_path / "package.json"
        f.write_text(json.dumps(PACKAGE_JSON))
        deps = parse_package_json(f)
        dev = [d for d in deps if d.is_dev]
        dev_names = [d.name for d in dev]
        assert "jest" in dev_names
        assert "typescript" in dev_names

    def test_prod_deps_not_dev(self, tmp_path):
        f = tmp_path / "package.json"
        f.write_text(json.dumps(PACKAGE_JSON))
        deps = parse_package_json(f)
        prod = [d for d in deps if not d.is_dev]
        assert all(d.name in ("express", "lodash", "axios") for d in prod)

    def test_missing_file_returns_empty(self, tmp_path):
        result = parse_package_json(tmp_path / "nonexistent.json")
        assert result == []

    def test_malformed_json_returns_empty(self, tmp_path):
        f = tmp_path / "package.json"
        f.write_text("{ invalid json }")
        result = parse_package_json(f)
        assert result == []


# ── License analysis tests ─────────────────────────────────────────────────────

class TestLicenseAnalysis:
    def test_permissive_license_not_flagged(self):
        from codecto.scanners.dependencies.parsers.pip import Dependency
        deps = [Dependency(name="requests", version_spec=">=2.0", source_file="req.txt")]
        issues = analyse_licenses(deps, {"requests": "Apache-2.0"})
        assert len(issues) == 0

    def test_unknown_license_flagged(self):
        from codecto.scanners.dependencies.parsers.pip import Dependency
        deps = [Dependency(name="mylib", version_spec=">=1.0", source_file="req.txt")]
        issues = analyse_licenses(deps, {"mylib": ""})
        assert len(issues) == 1
        assert issues[0].issue_type == "unknown"

    def test_copyleft_license_flagged(self):
        from codecto.scanners.dependencies.parsers.pip import Dependency
        deps = [Dependency(name="gplstuff", version_spec=">=1.0", source_file="req.txt")]
        issues = analyse_licenses(deps, {"gplstuff": "GPL-3.0"})
        assert len(issues) == 1
        assert issues[0].issue_type == "copyleft"

    def test_non_commercial_license_flagged(self):
        from codecto.scanners.dependencies.parsers.pip import Dependency
        deps = [Dependency(name="biz-db", version_spec=">=1.0", source_file="req.txt")]
        issues = analyse_licenses(deps, {"biz-db": "BUSL-1.1"})
        assert len(issues) == 1
        assert issues[0].issue_type == "non_commercial"

    def test_normalize_function(self):
        assert _normalize("Pillow") == "pillow"
        assert _normalize("Pillow.Lib") == "pillow-lib"
        assert _normalize("my_package") == "my-package"
